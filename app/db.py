import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def uid():
    return str(uuid4())


def now():
    return datetime.now(timezone.utc).isoformat()


def local():
    return os.getenv("COMPASS_MODE") == "local"


@contextmanager
def database(owner=None):
    url = os.getenv("DATABASE_URL")
    if url:
        import psycopg
        from psycopg.rows import dict_row

        db = psycopg.connect(
            url, row_factory=dict_row, connect_timeout=8, prepare_threshold=None
        )
    else:
        if not local():
            raise RuntimeError("Configure DATABASE_URL or explicitly select local mode")
        db = sqlite3.connect(os.getenv("SQLITE_PATH", "compass.db"), timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
    try:

        def query(sql, *args):
            cur = db.execute(sql.replace("?", "%s") if url else sql, args)
            return [dict(r) for r in cur.fetchall()] if cur.description else []

        with db:
            if url:
                query("SET LOCAL search_path TO compass,extensions,public")
                if owner:
                    query("SELECT set_config('compass.student', ?, true)", owner)
            yield query
    finally:
        db.close()


def init():
    if not os.getenv("DATABASE_URL") and not local():
        raise RuntimeError("Set DATABASE_URL in .env or choose local mode")
    if not os.getenv("DATABASE_URL"):
        with database() as q:
            sql = (Path(__file__).parents[1] / "db/schema.sql").read_text()
            sql += (
                (Path(__file__).parents[1] / "db/memory.sql")
                .read_text()
                .split("ALTER TABLE")[0]
            )
            sql += "CREATE TABLE local_embeddings(id TEXT PRIMARY KEY REFERENCES passages(id) ON DELETE CASCADE,data TEXT NOT NULL);"
            for s in (
                sql.replace("CREATE TABLE IF NOT EXISTS ", "CREATE TABLE ")
                .replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ")
                .replace("CREATE INDEX ", "CREATE INDEX IF NOT EXISTS ")
                .split(";")
            ):
                if s.strip():
                    q(s)
