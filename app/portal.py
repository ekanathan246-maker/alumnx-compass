"""Alumnx read-only connector. Do not log requests or tool payloads."""

import asyncio
import json
import logging
import re

from fastapi import HTTPException

from .jobs_setup import endpoint
from . import metrics
from .matching import clean, rank

KEYWORD = "search_jobs_by_keyword"
RESUME = "search_jobs_by_resume"


def resume(profile):
    lines = []
    for key in ["skills", "experience", "projects", "education"]:
        items = [clean(x) for x in profile.get(key, []) if clean(x)]
        if items:
            lines.append(key.title() + ": " + "; ".join(items))
    if profile.get("years_experience") is not None:
        lines.append(f"Years of experience: {profile['years_experience']}")
    if not lines:
        raise HTTPException(409, "Approve a profile with professional details first")
    return "\n".join(lines)


def listings(raw):
    jobs = []
    for block in re.split(r"(?m)^\s*\d+[.)]\s+(?=\*\*)", raw)[1:]:
        head = re.match(r"\*\*(.+?)\*\*(?:\s+at[ \t]+([^\n]+))?", block)
        link = re.search(
            r"(?im)^\s*Apply:\s*(https://(?:www\.)?alumnx\.com/jobs/[^\s]+)", block
        )
        if not head or not link:
            continue
        row = dict(title=head[1], company=head[2] or "", url=link[1])
        for m in re.finditer(
            r"(?i)\b(Skills|Experience|Location|Mode):\s*(.+?)(?=\s*\|\s*(?:Skills|Experience|Location|Mode):|\r?$)",
            block,
            re.M,
        ):
            row[m[1].lower()] = m[2].strip()
        jobs.append(row)
    if not jobs:
        raise ValueError("Unknown listing format")
    return jobs


def unpack(value):
    if isinstance(value, str):
        raw = value.strip()
        if raw.startswith("~~~"):
            raw = raw.strip("~")
        if raw.startswith(chr(96) * 3):
            raw = raw.strip(chr(96)).removeprefix("json").strip()
        try:
            return unpack(json.loads(raw))
        except json.JSONDecodeError:
            if re.search(
                r"^no (?:active |matching |relevant )?(?:jobs|results|matches)\b", raw, re.I
            ):
                return []
            return listings(raw)
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for k in (
            "jobs",
            "results",
            "matches",
            "data",
            "result",
            "items",
            "recommendations",
        ):
            if k in value and value[k] is not None:
                return unpack(value[k])
        if any(
            k in value for k in ("title", "job_title", "jobTitle", "position", "role")
        ):
            return [value]
    raise ValueError("Unknown result shape")


def arguments(tool, value):
    schema = tool.model_dump(by_alias=True)["inputSchema"]
    props = schema["properties"]
    aliases = (
        ("keyword", "query", "keywords", "search_term")
        if tool.name == KEYWORD
        else ("resume", "resume_text", "resumeText", "resume_content", "text")
    )
    key = next((k for k in aliases if k in props), None)
    required = schema.get("required", [])
    if not key and len(required) == 1:
        key = required[0]
    if not key and len(props) == 1:
        key = next(iter(props))
    if not key or set(required) - {key} or props[key].get("type") != "string":
        raise ValueError()
    args = {key: value}
    if tool.name == RESUME and "topN" in props:
        args["topN"] = min(60, int(props["topN"].get("maximum") or 60))
    return args


async def request(keyword, profile):
    url = endpoint()
    if not url:
        raise HTTPException(503, "Connect your Alumnx MCP link first")
    name = KEYWORD if keyword else RESUME
    value = clean(keyword) if keyword else resume(profile)
    if not value:
        raise HTTPException(422, "Enter a job keyword")
    for logger in ("httpx2", "httpcore2", "mcp.client.streamable_http"):
        logging.getLogger(logger).setLevel(logging.CRITICAL)
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with asyncio.timeout(25):
        async with streamable_http_client(url) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                tool = next(t for t in tools if t.name == name)
                args = arguments(tool, value)
                result = await session.call_tool(name, args)
                if result.is_error:
                    raise ValueError("Search failed")
                if result.structured_content is not None:
                    return unpack(result.structured_content)
                blocks = [b.text for b in result.content if hasattr(b, "text")]
                if not blocks:
                    raise ValueError()
                return [row for block in blocks for row in unpack(block)]


@metrics.measure("Candidate ranking")
def rerank(rows,profile,keyword):
    return rank(rows,profile,recommendations=not keyword)


async def search(keyword, profile):
    try:
        rows = await request(keyword, profile)
        cards = rerank(rows,profile,keyword)
        if metrics.benchmark.get() is not None and not keyword:
            metrics.benchmark.get()["candidates"] = len(rows)
        if rows and not cards and not any(isinstance(r,dict) and any(k in r for k in ("title","job_title","jobTitle","role","position")) for r in rows):
            raise ValueError()
        return cards
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            502, "Alumnx search unavailable or result format changed. Retry later."
        ) from None
