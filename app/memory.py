"""Bounded context, scoped to an already authorized thread."""

import re

from pydantic import BaseModel, Field


class Memory(BaseModel):
    goal: str = Field("", max_length=240)
    preference: str = Field("", max_length=180)


def read(q, cid):
    rows = q("SELECT goal,preference FROM thread_memory WHERE thread=?", cid)
    return rows[0] if rows else Memory().model_dump()


def terms(s):
    words = re.findall(r"[a-z0-9]+", s.lower())
    stop = set(
        "who what where when how is are which does would should be my it its he she her his they them their i we in of the on for that can a an to tell me about and from you your do did please there with this have has will any give more".split()
    )
    aliases = {
        "price": "fee",
        "fees": "fee",
        "cost": "fee",
        "founders": "founder",
        "founded": "founder",
        "courses": "program",
        "course": "program",
        "programs": "program",
        "stories": "story",
        "weeks": "week",
        "submit": "deliverables",
        "submission": "deliverables",
        "competition": "hunt",
        "interviews": "interview",
        "apis": "api",
        "plans": "plan",
        "winners": "prizes",
        "deadline": "deliverables",
        "length": "duration",
    }
    return {aliases.get(w, w) for w in words if w not in stop}


def context(q, thread, tid, text):
    mem = read(q, thread)
    rows = q(
        """SELECT question,answer FROM turns WHERE thread=? AND id<>? AND action='ask'
 AND created>COALESCE((SELECT reset_at FROM thread_memory WHERE thread=?),'')
 ORDER BY created DESC LIMIT 100""",
        thread,
        tid,
        thread,
    )
    keys = terms(text)
    recent = rows[:4]
    older = [r for r in rows[4:] if keys & terms(r["question"])]
    older.sort(key=lambda r: len(keys & terms(r["question"])), reverse=True)

    def compact(items):
        return [
            dict(question=r["question"][:360], answer=r["answer"][:500]) for r in items
        ]

    follow = (
        bool(
            re.search(
                r"\b(it|its|he|his|her|they|that|those|this|also|there|more|their)\b",
                text,
                re.I,
            )
        )
        or len(keys) <= 2
    )
    anchor = ""
    if follow:
        for row in rows[:10]:
            if re.search(
                r"\b(mentorship|accelerator|talent hunt|vijender|founder|orchard|cohort|workshops?)\b",
                row["question"],
                re.I,
            ):
                anchor = row["question"][:180]
                break
        if not anchor and rows:
            anchor = rows[0]["question"][:160]
    return dict(
        preferences=mem,
        related=compact(older[:2]),
        history=compact(recent[::-1]),
        anchor=anchor,
    )
