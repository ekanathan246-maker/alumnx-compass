"""Optional PostgreSQL retrieval for the small, curated overview."""

import json
from functools import lru_cache

from .db import local


@lru_cache(maxsize=1)
def encoder():
    from fastembed import TextEmbedding

    return TextEmbedding(model_name="BAAI/bge-small-en-v1.5")


def index(q, rows):
    for row, vec in zip(rows, encoder().embed([r[2] for r in rows]), strict=True):
        sql = "UPDATE passages SET embedding=?::vector WHERE id=?"
        if local():
            sql = "INSERT INTO local_embeddings(data,id) VALUES(?,?)"
        q(sql, json.dumps(vec.tolist()), row[0])


def dense(q, text):
    from pathlib import Path
    if (Path(__file__).parent/'weights').is_dir():
        from .inference import embed
        vec=embed(text)
    else:
        vec = next(iter(encoder().query_embed(text)))
    if local():
        import numpy as np

        rows = q(
            "SELECT p.id,page,body,data FROM passages p JOIN local_embeddings e ON p.id=e.id"
        )
        rows.sort(key=lambda r: -float(np.dot(vec, json.loads(r["data"]))))
        return [{k: r[k] for k in ("id", "page", "body")} for r in rows[:10]]
    return q(
        "SELECT id,page,body FROM passages WHERE embedding IS NOT NULL ORDER BY embedding <=> ?::vector LIMIT 10",
        json.dumps(vec.tolist()),
    )
