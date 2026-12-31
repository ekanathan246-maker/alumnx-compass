"""Live three-turn smoke test. Uses synthetic identities, not real sign-in."""

import os

from fastapi.testclient import TestClient

from .auth import user
from .db import local, uid
from .main import app


def run():
    if local() or not all(
        os.getenv(k) for k in ("GEMINI_API_KEY", "GEMINI_MODEL", "DATABASE_URL")
    ):
        raise SystemExit("Live credentials not configured")
    owner = "test-" + uid()
    app.dependency_overrides[user] = lambda: owner
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            base = "/v1/conversations"
            result = client.post(base, json={"title": "Synthetic live check"})
            assert result.status_code == 201, "DB write failed"
            path = base + "/" + result.json()["id"]
            try:
                assert (
                    client.put(
                        path + "/memory", json={"preference": "Be concise"}
                    ).status_code
                    == 200
                )
                for i, text in enumerate(
                    [
                        "Who founded Alumnx AI Labs?",
                        "What is his role at the company?",
                        "What is his favourite ice cream flavour?",
                    ]
                ):
                    body = dict(text=text, request_id=uid())
                    response = client.post(path + "/messages", json=body)
                    assert response.status_code == 200, "Message request failed"
                    row = response.json()
                    assert row["events"] and row["events"][0]["status"] == "ok", (
                        "Gemini unavailable"
                    )
                    if i < 2:
                        assert row["evidence"] and row["evidence"][0].get("quote"), (
                            "No supported answer"
                        )
                        print(
                            "Verified source excerpt on page",
                            row["evidence"][0]["page"],
                        )
                    else:
                        assert row["gap"] == 1, "Expected abstention"
                    assert (
                        client.post(path + "/messages", json=body).json()["id"]
                        == row["id"]
                    )
                assert len(client.get(path + "/messages").json()) == 3
                assert (
                    client.put(
                        "/v1/messages/" + row["id"] + "/feedback",
                        json={"rating": "neutral"},
                    ).status_code
                    == 200
                )
                print("Usage", client.get(path + "/usage").json())
                app.dependency_overrides[user] = lambda: "other-" + uid()
                assert client.get(path + "/messages").status_code == 404
                print("History, isolation, feedback, retries and abstention passed")
            finally:
                app.dependency_overrides[user] = lambda: owner
                assert client.delete(path).status_code == 204, "Cleanup failed"
    finally:
        app.dependency_overrides.pop(user, None)


if __name__ == "__main__":
    run()
