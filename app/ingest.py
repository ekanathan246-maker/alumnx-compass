import re
import sys

from dotenv import load_dotenv
from pypdf import PdfReader

from .db import database, init


def ingest(file):
    pages = PdfReader(file).pages
    rows = []
    for n, page in enumerate(pages, 1):
        text = re.sub(r"-\s+", "-", " ".join(page.extract_text().split()))
        words = text.split()
        for i in range(0, len(words), 105):
            rows.append((f"{n}-{i}", n, " ".join(words[i : i + 135])))
    if not rows:
        raise ValueError("No readable text")
    with database() as q:
        q("DELETE FROM passages")
        for row in rows:
            q("INSERT INTO passages(id,page,body) VALUES(?,?,?)", *row)
        import os

        if os.getenv("COMPASS_HYBRID") == "1":
            from .vectors import index

            index(q, rows)
    print(len(pages), "pages,", len(rows), "passages")


if __name__ == "__main__":
    load_dotenv()
    init()
    ingest(sys.argv[1])
