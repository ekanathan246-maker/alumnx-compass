"""Exercise a synthetic DOCX through chat with live Supabase, MCP and Gemini."""

import io

from docx import Document
from fastapi.testclient import TestClient

from .auth import user
from .db import local, uid
from .main import app


def run():
    if local():
        raise SystemExit("Use server mode for the live check")
    owner = "synthetic-" + uid()
    app.dependency_overrides[user] = lambda: owner
    base = "/v1/conversations"
    profile = "/v1/profile"
    try:
        with TestClient(app, raise_server_exceptions=False) as c:
            doc = Document()
            for line in [
                "Skills",
                "Python, SQL, FastAPI, PostgreSQL, LangChain",
                "Projects",
                "Built a RAG assistant with vector databases",
                "Education",
                "B.Tech Computer Science",
                "Experience",
                "Software engineering intern",
            ]:
                doc.add_paragraph(line)
            buf = io.BytesIO()
            doc.save(buf)
            draft = c.post(
                "/v1/resumes/preview", files={"file": ("demo.docx", buf.getvalue())}
            ).json()
            assert "Python" in draft["skills"]
            draft["years_experience"] = 0
            path = (
                base
                + "/"
                + c.post(base, json={"title": "Synthetic MCP check"}).json()["id"]
            )
            try:
                assert c.put(profile, json=draft).status_code == 200
                for action, text in [
                    ("keyword", "Python"),
                    ("resume", "Find jobs for my profile"),
                ]:
                    response = c.post(
                        path + "/messages",
                        json=dict(text=text, action=action, request_id=uid()),
                    )
                    assert response.status_code == 200, response.status_code
                    turn = response.json()
                    cards = turn["evidence"]
                    assert cards and all(r["url"].startswith("https://") for r in cards)
                    summary = c.get(
                        "/v1/messages/" + turn["id"] + "/job-insights"
                    ).json()
                    print(
                        action,
                        summary["jobs"],
                        "cards",
                        summary["scored"],
                        "scored",
                        len(summary["recurring_skills"]),
                        "recurring skills",
                    )
                    print("Sentiment stage:", [e["status"] for e in turn["events"]])
                    if action == "resume":
                        assert summary["scored"] > 0
                        print(
                            "Top result",
                            {
                                k: cards[0][k]
                                for k in (
                                    "title",
                                    "company",
                                    "coverage",
                                    "url",
                                    "matched",
                                    "unverified",
                                )
                            },
                        )
                assert len(c.get(path + "/messages").json()) == 2
            finally:
                deleted = c.delete(path)
                cleared = c.delete(profile)
                assert deleted.status_code == cleared.status_code == 204
                print("Temporary conversation and profile removed")
    finally:
        app.dependency_overrides.pop(user, None)


if __name__ == "__main__":
    run()
