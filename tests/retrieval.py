"""Run from project root with python -m tests.retrieval after hybrid ingestion."""

from dotenv import load_dotenv

from app.db import database
from app.search import fuse, lexical
from app.vectors import dense

cases = [
    ("Who founded Alumnx AI Labs?", {2, 4}),
    ("Where is the company based?", {2}),
    ("Tell me about Vijender's background", {4}),
    ("What are the training plans?", {5}),
    ("What is covered in week 4?", {6}),
    ("Which APIs will I learn to use?", {7}),
    ("Is there priority support after the course?", {8}),
    ("How can I prepare for interviews?", {11}),
    ("Do you teach RAG and embeddings?", {6, 10}),
    ("Is there a project that helps researchers read papers?", {13}),
    ("How does the farm drone work?", {14}),
    ("Tell me about Deepanshu's career outcome", {14}),
    ("Which former student works at GlobalData?", {15}),
    ("What do the talent hunt winners get?", {16}),
    ("What must I submit for the competition?", {17}),
    ("Is there career counselling during the hunt?", {17}),
]

if __name__ == "__main__":
    load_dotenv()
    with database() as q:
        rows = q("SELECT id,page,body FROM passages ORDER BY page,id")
        assert rows
        counts = [0, 0]
        print("| Question | Reference page | BM25 top 3 | Hybrid top 3 |")
        print("|---|---|---|---|")
        for question, expected in cases:
            lex = lexical(rows, question, "")
            hybrid = fuse([lex, dense(q, question)])
            pages = [[p["page"] for p in group[:3]] for group in (lex, hybrid)]
            for i, ids in enumerate(pages):
                counts[i] += bool(expected.intersection(ids))
            print(
                "|", question, "|", sorted(expected), "|", pages[0], "|", pages[1], "|"
            )
        print(
            "\nPage hits in the first three passages across",
            len(cases),
            "questions. BM25",
            counts[0],
            "/ hybrid",
            counts[1],
        )
