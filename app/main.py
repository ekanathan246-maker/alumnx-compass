import asyncio
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from uuid import UUID

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import metrics, agent, careers, jobs_setup, memory
from .auth import admin, user
from .db import database, init, local, now, uid
from .matching import insights
from .private_settings import load_private

load_dotenv()
load_private()


@asynccontextmanager
async def lifespan(app):
    if local() and os.getenv("DATABASE_URL"):
        raise RuntimeError("Local tokens require SQLite")
    init()
    yield


app = FastAPI(
    docs_url=None if os.getenv("VERCEL") else "/docs",
    redoc_url=None,
    title="Alumnx Compass",
    version="1.0",
    lifespan=lifespan,
)
api = APIRouter(prefix="/v1")
Owner = Depends(user)


@api.get("/config")
def client_settings():
    key = os.getenv("SUPABASE_ANON_KEY", "")
    if not key.startswith("sb_publishable_"):
        key = ""
    return dict(url=os.getenv("SUPABASE_URL", ""), key=key, local=local())


@api.get("/me")
def me(owner=Owner):
    try:
        admin(owner)
        return {"admin": True}
    except HTTPException:
        return {"admin": False}


@api.get("/jobs")
def searches(owner=Owner):
    with database(owner) as q:
        rows = q(
            "SELECT t.id,t.created,t.question,t.thread,t.evidence FROM turns t JOIN conversations c ON c.id=t.thread WHERE c.owner_id=? AND t.category='jobs' ORDER BY t.created DESC LIMIT 30",
            owner,
        )
        for row in rows:
            row["evidence"] = json.loads(row["evidence"])
        return rows


class Thread(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class Message(BaseModel):
    request_id: UUID
    text: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    action: Literal["ask", "keyword", "resume"] = "ask"


class Feedback(BaseModel):
    rating: Literal["happy", "neutral", "not_happy"]


def own(q, cid, owner):
    if not q("SELECT id FROM conversations WHERE id=? AND owner_id=?", cid, owner):
        raise HTTPException(404, "Conversation unavailable")


def profile(q, owner):
    rows = q("SELECT data FROM profiles WHERE owner_id=?", owner)
    return json.loads(rows[0]["data"]) if rows else {}


def expand(q, row):
    row["evidence"] = json.loads(row["evidence"])
    row["events"] = q("SELECT * FROM usage_events WHERE turn_id=?", row["id"])
    row["usage"] = agent.totals(row["events"])
    return row


@app.get("/health")
def health():
    with database() as q:
        return dict(
            passages=q("SELECT count(*) AS n FROM passages")[0]["n"],
            mode="local" if local() else "server",
            generation=bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")),
            jobs=bool(jobs_setup.endpoint()),
        )


@api.post("/conversations", status_code=201)
def create(body: Thread, owner=Owner):
    with database(owner) as q:
        cid = uid()
        q("INSERT INTO conversations VALUES(?,?,?,?)", cid, owner, body.title, now())
        return dict(id=cid, title=body.title)


@api.get("/conversations")
def threads(owner=Owner):
    with database(owner) as q:
        return q(
            "SELECT id,title,created FROM conversations WHERE owner_id=? ORDER BY created DESC",
            owner,
        )


@api.delete("/conversations/{cid}", status_code=204)
def remove(cid: str, owner=Owner):
    with database(owner) as q:
        own(q, cid, owner)
        q("DELETE FROM conversations WHERE id=? AND owner_id=?", cid, owner)


@api.get("/conversations/{cid}/messages")
def history(cid: str, owner=Owner):
    with database(owner) as q:
        own(q, cid, owner)
        rows = q(
            "SELECT t.*,f.rating FROM turns t LEFT JOIN feedback f ON f.turn_id=t.id WHERE thread=? ORDER BY created",
            cid,
        )
        return [expand(q, r) for r in rows]


@api.get("/conversations/{cid}/usage")
def usage(cid: str, owner=Owner):
    with database(owner) as q:
        own(q, cid, owner)
        return agent.totals(
            q(
                "SELECT u.* FROM usage_events u JOIN turns t ON u.turn_id=t.id WHERE thread=?",
                cid,
            )
        )


@metrics.measure("Job recommendations")
def recommend(keyword, candidate):
    return asyncio.run(careers.search(keyword, candidate))


@api.post("/conversations/{cid}/messages")
def send(cid: str, body: Message, owner=Owner):
    with database(owner) as q:
        if local():
            q("BEGIN IMMEDIATE")
        else:
            q(
                "SELECT id FROM conversations WHERE id=? AND owner_id=? FOR UPDATE",
                cid,
                owner,
            )
        own(q, cid, owner)
        key = str(body.request_id)
        previous = q("SELECT * FROM turns WHERE thread=? AND request_id=?", cid, key)
        if previous:
            if (
                previous[0]["question"] != body.text
                or previous[0]["action"] != body.action
            ):
                raise HTTPException(409, "Request ID reused with different input")
            return expand(q, previous[0])
        if os.getenv("VERCEL"):
            q("SELECT pg_advisory_xact_lock(hashtext(?))", owner)
            recent = q(
                "SELECT count(*) AS n FROM turns WHERE created::timestamptz > now()-interval '1 minute'"
            )
            if recent[0]["n"] >= 8:
                raise HTTPException(
                    429, "Please wait a minute before sending more messages."
                )
        tid = uid()
        q(
            "INSERT INTO turns(id,thread,request_id,question,category,answer,evidence,gap,created,action) VALUES(?,?,?,?,?,?,?,?,?,?)",
            tid,
            cid,
            key,
            body.text,
            "other",
            "",
            "[]",
            0,
            now(),
            body.action,
        )
        if body.action == "ask":
            msg, evidence, gap, category, sentiment = agent.answer(
                q, tid, cid, body.text
            )
        else:
            p = profile(q, owner)
            if body.action == "resume" and not any(p.values()):
                raise HTTPException(409, "Approve a profile first")
            evidence = recommend(body.text if body.action == "keyword" else "", p)
            msg = (
                f"{len(evidence)} job results"
                if evidence
                else "No verified matches. Check your profile or search by keyword." if body.action == "resume"
                else "No matching openings found. Try a broader job title."
            )
            if evidence and evidence[0]["coverage"] is not None:
                best = evidence[0]
                msg += f". Top result: {best['title']} ({best['coverage']}% documented coverage)."
                if best["unverified"]:
                    msg += " Check: " + ", ".join(best["unverified"][:3])
                gaps = insights(evidence)["recurring_skills"]
                if gaps:
                    msg += f". Across these results, {gaps[0]['skill']} appears in {gaps[0]['jobs']} listings without a profile match."
            gap = 0
            category = "jobs"
            prior = q(
                "SELECT question,answer FROM turns WHERE thread=? AND id<>? AND created>COALESCE((SELECT reset_at FROM thread_memory WHERE thread=turns.thread),'') ORDER BY created DESC LIMIT 3",
                cid,
                tid,
            )
            sentiment = agent.generate(
                q,
                tid,
                dict(question=body.text, history=prior[::-1], passages=[]),
                "job_sentiment",
            ).get("sentiment")
            if sentiment not in ("happy", "neutral", "not_happy"):
                sentiment = None
        q(
            "UPDATE turns SET answer=?,evidence=?,gap=?,category=?,inferred=? WHERE id=?",
            msg,
            json.dumps(evidence),
            gap,
            category,
            sentiment,
            tid,
        )
        return expand(q, q("SELECT * FROM turns WHERE id=?", tid)[0])


@api.put("/messages/{tid}/feedback")
def rate(tid: str, body: Feedback, owner=Owner):
    with database(owner) as q:
        if not q(
            "SELECT t.id FROM turns t JOIN conversations c ON t.thread=c.id WHERE t.id=? AND c.owner_id=?",
            tid,
            owner,
        ):
            raise HTTPException(404)
        q(
            "INSERT INTO feedback VALUES(?,?,?) ON CONFLICT(turn_id) DO UPDATE SET rating=excluded.rating,updated=excluded.updated",
            tid,
            body.rating,
            now(),
        )
        return body


@api.post("/resumes/preview")
def preview(file: UploadFile, owner=Owner):
    data = file.file.read(5000001)
    if len(data) > 5000000:
        raise HTTPException(413, "Maximum file size is 5 MB")
    return careers.parse(file.filename or "", data)


@api.get("/messages/{tid}/job-insights")
def job_insights(tid: str, owner=Owner):
    """Aggregate a saved search without sending the profile again."""
    with database(owner) as q:
        rows = q(
            "SELECT t.evidence FROM turns t JOIN conversations c ON t.thread=c.id WHERE t.id=? AND c.owner_id=? AND t.category='jobs'",
            tid,
            owner,
        )
        if not rows:
            raise HTTPException(404, "Job search unavailable")
        return insights(json.loads(rows[0]["evidence"]))


@api.put("/profile")
def approve(body: careers.Profile, owner=Owner):
    if len(body.model_dump_json()) > 15000:
        raise HTTPException(413)
    with database(owner) as q:
        q(
            "INSERT INTO profiles VALUES(?,?,?) ON CONFLICT(owner_id) DO UPDATE SET data=excluded.data,updated=excluded.updated",
            owner,
            body.model_dump_json(),
            now(),
        )
    return body


@api.get("/profile")
def read_profile(owner=Owner):
    with database(owner) as q:
        return profile(q, owner)


@api.delete("/profile", status_code=204)
def delete_profile(owner=Owner):
    with database(owner) as q:
        q("DELETE FROM profiles WHERE owner_id=?", owner)


@api.get("/admin/analytics")
def analytics(cid: str | None = None, owner=Depends(admin)):
    with database(owner) as q:
        where = " WHERE t.thread=?" if cid else ""
        args = [cid] if cid else []
        rows = q(
            "SELECT t.thread,t.category,t.gap,t.inferred,t.created,f.rating FROM turns t LEFT JOIN feedback f ON t.id=f.turn_id"
            + where,
            *args,
        )
        events = q(
            "SELECT u.* FROM usage_events u JOIN turns t ON t.id=u.turn_id" + where,
            *args,
        )
        from collections import Counter

        return dict(
            **agent.summary(rows),
            performance=metrics.snapshot() if not cid else None,
            activity=Counter(r["created"][:10] for r in rows),
            usage=agent.totals(events),
            conversations=sorted({x["thread"] for x in rows}),
        )


@api.get("/conversations/{cid}/memory")
def recall(cid: str, owner=Owner):
    with database(owner) as q:
        own(q, cid, owner)
        return memory.read(q, cid)


@api.put("/conversations/{cid}/memory")
def pin(cid: str, body: memory.Memory, owner=Owner):
    with database(owner) as q:
        own(q, cid, owner)
        q(
            "INSERT INTO thread_memory(thread,goal,preference) VALUES(?,?,?) ON CONFLICT(thread) DO UPDATE SET goal=excluded.goal,preference=excluded.preference",
            cid,
            body.goal,
            body.preference,
        )
        return body


@api.delete("/conversations/{cid}/memory", status_code=204)
def forget(cid: str, owner=Owner):
    with database(owner) as q:
        own(q, cid, owner)
        q(
            "INSERT INTO thread_memory(thread,reset_at) VALUES(?,?) ON CONFLICT(thread) DO UPDATE SET goal='',preference='',reset_at=excluded.reset_at",
            cid,
            now(),
        )


def evaluator(owner=Depends(admin)):
    if not getattr(app.state, "desktop", False):
        raise HTTPException(403, "Desktop only")
    from . import evaluation
    return evaluation


@api.get("/admin/evaluations")
def evaluate(refresh: bool=False, engine=Depends(evaluator)):
    return engine.dashboard(refresh)


@api.post("/admin/evaluations/run", status_code=202)
def run_evaluation(engine=Depends(evaluator)):
    return engine.launch()


@api.get("/admin/evaluations/status")
def evaluation_status(engine=Depends(evaluator)):
    return engine.status()


app.include_router(api)
dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if (dist / "index.html").exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="web")
