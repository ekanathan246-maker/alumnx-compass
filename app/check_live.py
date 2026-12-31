"""Verify the private connection and Gemini with a rolled-back synthetic turn."""

import os

from dotenv import load_dotenv

from .agent import answer
from .db import database, now, uid


class Rollback(Exception):
    pass


def main():
    load_dotenv()
    from .private_settings import load_private

    load_private()
    required = [
        "DATABASE_URL",
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "SUPABASE_URL",
        "SUPABASE_ANON_KEY",
    ]
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        raise SystemExit("Missing settings: " + ", ".join(missing))
    if os.getenv("COMPASS_MODE") == "local" or os.getenv("COMPASS_HYBRID") != "1":
        raise SystemExit("Select server mode with hybrid search enabled")
    try:
        with database() as q:
            cid, tid = uid(), uid()
            if not q("SELECT id FROM passages WHERE embedding IS NOT NULL LIMIT 1"):
                raise SystemExit("Index missing")
            q(
                "INSERT INTO conversations VALUES(?,?,?,?)",
                cid,
                "synthetic",
                "Check",
                now(),
            )
            question = "Who founded Alumnx AI Labs?"
            q(
                "INSERT INTO turns(id,thread,request_id,question,category,answer,evidence,gap,created,action) VALUES(?,?,?,?,?,?,?,?,?,?)",
                tid,
                cid,
                uid(),
                question,
                "other",
                "",
                "[]",
                0,
                now(),
                "ask",
            )
            msg, docs, gap, _, _ = answer(q, tid, cid, question)
            if (
                gap
                or not docs
                or "quote" not in docs[0]
                or "vijender" not in msg.lower()
            ):
                raise SystemExit(
                    "No verified founder answer. Check Gemini settings and passages."
                )
            print("Verified founder response. Pages", [d["page"] for d in docs])
            print(
                q(
                    "SELECT stage,status,input_tokens,output_tokens,cost_usd FROM usage_events WHERE turn_id=?",
                    tid,
                )
            )
            raise Rollback
    except Rollback:
        pass


if __name__ == "__main__":
    main()
