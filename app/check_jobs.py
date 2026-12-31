"""Live read-only smoke test, no real resume or user profile."""

import asyncio

from dotenv import load_dotenv
from fastapi import HTTPException

from .portal import search


async def check():
    load_dotenv()
    profile = dict(
        skills=["Python", "SQL", "FastAPI", "PostgreSQL"],
        projects=["Built a Python API with FastAPI"],
        education=["B.Tech in Computer Science"],
        experience=["Software development internship"],
        years_experience=0,
    )
    failed = False
    for keyword in ["Python", ""]:
        mode = "keyword" if keyword else "resume"
        try:
            cards = await search(keyword, profile)
            print(
                mode,
                len(cards),
                "valid cards,",
                sum(c["coverage"] is not None for c in cards),
                "scored",
            )
        except HTTPException as exc:
            print(mode, exc.status_code, exc.detail)
            failed = True
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(check())
