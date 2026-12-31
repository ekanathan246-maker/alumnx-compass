"""Fixed reference cases. Only the generated trace IDs leave the scoring process as links."""
import json
import logging
import os
import re
from pathlib import Path
from uuid import uuid4

from . import agent, metrics
from .db import database, local, now, uid
from .main import recommend

STORE = Path(__file__).resolve().parents[1] / ".evaluation.json"
QA = [
    ("Who founded Alumnx AI Labs? Give only the full name.", 2, "Vijender Pochampally"),
    ("Which city is Alumnx AI Labs based in? Answer with the city only.", 2, "Hyderabad"),
    ("What is the theme of Week 1 of the AI FDE curriculum? Give just the theme.", 6, "Generative AI & LLM Foundations"),
    ("Which technology does the farm drone use to estimate yield? Answer in two words.", 14, "computer vision"),
    ("How long should the FDE Talent Hunt explanation video be? Give the range in minutes.", 17, "2 to 3 minutes"),
    ("What is the founder’s favourite ice cream flavour?", None, None),
    ("What is the Wi-Fi password for the Alumnx training room?", None, None),
]
PROFILES = [
    ("AI engineering", ["Python", "SQL", "FastAPI", "PostgreSQL", "LangChain", "RAG"]),
    ("Frontend engineering", ["React", "JavaScript", "TypeScript", "Next.js", "Git", "REST API"]),
    ("Data analytics", ["Python", "SQL", "Tableau", "Power BI", "Excel", "Pandas"]),
]


def norm(text):
    text = re.sub(r"(?i)\bbetween\s+(\d+)\s+and\s+(\d+)\b", r"\1 to \2", text)
    return " ".join(re.findall(r"\w+", text.lower().replace("&", " and ").replace("–", " to ").replace("-", " to ")))


def grade(case, msg, evidence, gap, success, pages):
    question, page, ref = case
    quoted = [e["quote"] for e in evidence if e.get("quote") and e["quote"] in e["body"]]
    row = dict(kind="qa" if page else "unknown", title=question, reference=ref,
               expected=page, answer=msg, quotes=quoted, cited=[e["page"] for e in evidence if e.get("quote")],
               status="error" if not success else "abstained" if gap else "answered")
    if page:
        row["retrieval"] = page in pages[:5]
    if success and not gap and page:
        row["grounded"] = (norm(ref) in norm(msg) and any(norm(ref) in norm(q) for q in quoted))
    if success and not page:
        row["hallucination"] = not bool(gap)
    return row


class Rollback(Exception):
    pass


def ask(case, capture):
    owner = "evaluation-" + uid()
    cid, tid = uid(), uid()
    try:
        with database(owner) as q:
            q("INSERT INTO conversations VALUES(?,?,?,?)", cid, owner, "Evaluation", now())
            q("INSERT INTO turns(id,thread,request_id,question,category,answer,evidence,gap,created,action) VALUES(?,?,?,?,?,?,?,?,?,?)",
              tid,cid,uid(),case[0],"other","","[]",0,now(),"ask")
            msg, docs, gap, _, _ = agent.answer(q, tid, cid, case[0])
            ok = any(r["status"] == "ok" for r in q("SELECT status FROM usage_events WHERE turn_id=?",tid))
            result = grade(case,msg,docs,gap,ok,capture.get("pages",[]))
            raise Rollback
    except Rollback:
        return result


def jobs(case):
    title, skills = case
    cards = recommend("",dict(skills=skills, years_experience=1))
    top = [dict(title=c["title"], company=c["company"], coverage=c["coverage"],
                gap=c["experience_gap"], matched=c["matched"]) for c in cards[:5]]
    return dict(kind="jobs", ranker="evidence-v2", title=title, skills=skills, cards=top,
                status="ranked" if top else "empty")


def run(jobs_only=False):
    if local() or os.getenv("COMPASS_HYBRID")!="1" or not metrics.credentials():
        raise SystemExit("Live hybrid mode and Langfuse are required.")
    logging.disable(logging.CRITICAL)
    batch = uuid4().hex
    data = json.loads(STORE.read_text(encoding="utf8")) if STORE.exists() else []
    failures = 0
    for case in (PROFILES if jobs_only else QA + PROFILES):
        capture = dict(batch=batch)
        token = metrics.benchmark.set(capture)
        try:
            info = ask(case,capture) if len(case)==3 else jobs(case)
            capture.update(info)
        except Exception as err:
            failures += 1
            capture.update(kind="jobs" if len(case)==2 else "qa" if case[1] else "unknown",
                           title=case[0],status="error")
            print(type(err).__name__)
        finally:
            metrics.benchmark.reset(token)
        if "id" not in capture:
            capture["id"] = "untraced-" + uid()
        data.append(capture)
        temp = STORE.with_suffix(".tmp")
        temp.write_text(json.dumps(data[-300:]),encoding="utf8")
        temp.replace(STORE)
        print(case[0],capture["status"],capture.get("grounded"),capture.get("pages"),flush=True)
    metrics._pool.shutdown(wait=True)
    print("Export",metrics.snapshot()["langfuse"],"Exceptions",failures)


if __name__=="__main__":
    import sys
    run("--jobs" in sys.argv)
