"""BM25 + optional dense search, fused by reciprocal rank."""

import os
import re
from collections import Counter
from math import log

from .memory import terms


def lexical(rows, text, anchor):
    query = terms(text)
    context = terms(anchor) - query
    bags = [
        Counter(t for w in re.findall("[a-z0-9]+", r["body"].lower()) for t in terms(w))
        for r in rows
    ]
    counts = Counter(t for b in bags for t in b)
    avg = sum(map(lambda b: sum(b.values()), bags)) / max(1, len(rows)) or 1
    scored = []
    for row, b in zip(rows, bags):
        k = 1.2 * (0.25 + 0.75 * sum(b.values()) / avg)
        score = sum(
            (1 if t in query else 0.32)
            * log((len(rows) + 1) / (counts[t] + 0.5))
            * b[t]
            * 2.2
            / (b[t] + k)
            for t in sorted(query | context)
        )
        words = re.findall("[a-z0-9]+", text.lower())
        body = " " + " ".join(re.findall("[a-z0-9]+", row["body"].lower())) + " "
        for left, right in zip(words, words[1:]):
            if terms(left) and terms(right) and f" {left} {right} " in body:
                score += 7
        for number in re.findall(r"\bweek\s+(\d+)", text.lower()):
            if re.search(r"\bweek\s+" + number + r"\b", row["body"], re.I):
                score += 8
        if score:
            scored.append((score, row))
    return [r for _, r in sorted(scored, key=lambda pair: -pair[0])[:10]]


def fuse(groups):
    scores = {}
    docs = {}
    for group in groups:
        for i, row in enumerate(group):
            key = row["id"]
            docs[key] = row
            scores[key] = scores.get(key, 0) + (1.4 if group is groups[0] else 1) / (
                2 + i
            )
    ordered = [docs[k] for k in sorted(scores, key=scores.get, reverse=True)]
    primary = []
    extra = []
    seen = set()
    for r in ordered:
        (extra if r["page"] in seen else primary).append(r)
        seen.add(r["page"])
    return (primary[:3] + [r for r in ordered if r not in primary[:3]])[:5]


def retrieve(q, text, anchor=""):
    rows = q("SELECT id,page,body FROM passages ORDER BY page,id")
    groups = [lexical(rows, text, anchor)]
    if os.getenv("COMPASS_HYBRID") == "1":
        from .vectors import dense

        groups.append(dense(q, (text + " " + anchor).strip()))
    return fuse(groups)
