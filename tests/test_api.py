import io
import os
import tempfile
import unittest
import uuid
from unittest.mock import Mock, patch

from docx import Document
from fastapi.testclient import TestClient

from app.careers import rank
from app.db import database
from app.main import app


class Tests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        env = patch.dict(
            os.environ,
            dict(
                COMPASS_MODE="local",
                COMPASS_HYBRID="0",
                SQLITE_PATH=d.name + "/test.db",
                DATABASE_URL="",
                GEMINI_MODEL="",
                GEMINI_API_KEY="",
                ALUMNX_MCP_URL="",
            ),
        )
        env.start()
        self.addCleanup(env.stop)
        self.c = TestClient(app).__enter__()
        self.addCleanup(self.c.__exit__, None, None, None)
        self.login("student")
        self.cid = self.c.post("/v1/conversations", json={"title": "Test"}).json()["id"]
        self.path = "/v1/conversations/" + self.cid + "/messages"
        self.body = dict(request_id=str(uuid.uuid4()), text="Python")
        with database() as q:
            q("INSERT INTO passages VALUES(?,?,?)", "1-0", 1, "Python course")

    def login(self, key):
        self.c.headers["Authorization"] = "Bearer " + key

    def send(self):
        return self.c.post(self.path, json=self.body)

    def test_isolation(self):
        tid = self.send().json()["id"]
        self.login("second")
        self.assertEqual(self.c.get(self.path).status_code, 404)
        self.assertEqual(self.send().status_code, 404)
        self.assertEqual(
            self.c.put(
                "/v1/messages/" + tid + "/feedback", json=dict(rating="happy")
            ).status_code,
            404,
        )
        self.assertEqual(self.c.get("/v1/admin/analytics").status_code, 403)

    def test_duplicate(self):
        self.assertEqual(self.send().json()["id"], self.send().json()["id"])
        self.body["text"] = "different"
        self.assertEqual(self.send().status_code, 409)
        self.assertEqual(len(self.c.get(self.path).json()), 1)

    def test_gap(self):
        self.body["text"] = "bananas"
        self.assertEqual(self.send().json()["gap"], 1)

    def test_docx(self):
        doc = Document()
        doc.add_paragraph("Python developer")
        b = io.BytesIO()
        doc.save(b)
        draft = self.c.post(
            "/v1/resumes/preview", files={"file": ("example.docx", b.getvalue())}
        ).json()
        self.assertIn("Python", draft["skills"])
        self.assertEqual(self.c.get("/v1/profile").json(), {})
        self.c.put("/v1/profile", json=draft)
        self.assertEqual(self.c.get("/v1/profile").json(), draft)
        self.c.delete("/v1/profile")
        self.assertEqual(self.c.get("/v1/profile").json(), {})

    def test_jobs(self):
        self.body["action"] = "resume"
        self.assertEqual(self.send().status_code, 409)
        self.c.put("/v1/profile", json=dict(skills=["Python"]))
        self.assertEqual(self.send().status_code, 503)
        self.assertEqual(self.c.get(self.path).json(), [])
        with patch("app.careers.search", return_value=[]):
            self.assertEqual(self.send().json()["category"], "jobs")

    def test_ranking(self):
        rows = [
            dict(title="Engineer", url=u, skills=["SQL", "Python"])
            for u in ["https://example.org", "javascript:a", "https://example.org"]
        ]
        cards = rank(rows, dict(skills=["Python"]))
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["coverage"], 50)

    @patch(
        "app.agent.generate", return_value=dict(answer="unsupported", sources=["bad"])
    )
    def test_citation(self, m):
        self.assertEqual(self.send().json()["gap"], 1)

    @patch("app.agent.httpx.post")
    def test_usage(self, m):
        os.environ.update(
            GEMINI_MODEL="test",
            GEMINI_API_KEY="test",
            INPUT_USD_M="1",
            OUTPUT_USD_M="2",
        )
        m.return_value = Mock()
        m.return_value.json.return_value = {
            "usageMetadata": {"promptTokenCount": 10, "totalTokenCount": 15},
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": '{"answer":"Python course","citations":[{"id":"1-0","quote":"Python course"}],"sentiment":"neutral"}'
                            }
                        ]
                    }
                }
            ],
        }
        row = self.send().json()
        self.assertEqual(row["usage"]["known_cost_usd"], 0.00002)
        self.assertEqual(row["evidence"][0]["page"], 1)
        self.login("admin")
        self.assertEqual(
            self.c.get("/v1/admin/analytics").json()["ai_only"], {"neutral": 1}
        )
        self.login("student")
        self.c.put("/v1/messages/" + row["id"] + "/feedback", json=dict(rating="happy"))
        self.login("admin")
        data = self.c.get("/v1/admin/analytics").json()
        self.assertEqual(data["human"], {"happy": 1})
        self.assertFalse(data["ai_only"])

    @patch("app.agent.generate", return_value={})
    def test_memory(self, m):
        url = self.path.replace("/messages", "/memory")
        pinned = {"goal": "Build an agent", "preference": "Short replies"}
        self.assertEqual(self.c.put(url, json=pinned).json(), pinned)
        self.body["text"] = "Tell me about the FDE Accelerator"
        self.send()
        self.body.update(text="How long is it?", request_id=str(uuid.uuid4()))
        self.send()
        payload = m.call_args.args[2]
        self.assertIn("Accelerator", payload["anchor"])
        self.assertEqual(payload["preferences"], pinned)
        self.login("second")
        self.assertEqual(self.c.get(url).status_code, 404)
        self.assertEqual(self.c.delete(url).status_code, 404)
        self.login("student")
        self.assertEqual(self.c.delete(url).status_code, 204)
        self.body.update(request_id=str(uuid.uuid4()))
        self.send()
        payload = m.call_args.args[2]
        self.assertFalse(
            payload["history"] or payload["anchor"] or payload["preferences"]["goal"]
        )
        self.assertEqual(len(self.c.get(self.path).json()), 3)

    @patch("app.agent.generate", return_value={})
    def test_older_turn(self, m):
        for text in [
            "Python course",
            "fees",
            "company",
            "support",
            "duration",
            "founders",
            "Python again",
        ]:
            self.body.update(text=text, request_id=str(uuid.uuid4()))
            self.send()
        payload = m.call_args.args[2]
        self.assertEqual(payload["related"][0]["question"], "Python course")
        self.assertEqual(len(payload["history"]), 4)

    @patch(
        "app.agent.generate",
        return_value=dict(
            answer="unsupported", sources=["1-0"], quotes=["invented sentence"]
        ),
    )
    def test_fake_quote(self, m):
        self.assertEqual(self.send().json()["gap"], 1)

    def test_job_insights_owner(self):
        self.body["action"] = "keyword"
        with patch(
            "app.careers.search",
            return_value=[dict(title="Role", coverage=50, unverified=["Python"])] * 2,
        ):
            tid = self.send().json()["id"]
        url = "/v1/messages/" + tid + "/job-insights"
        self.assertEqual(self.c.get(url).json()["recurring_skills"][0]["jobs"], 2)
        self.login("second")
        self.assertEqual(self.c.get(url).status_code, 404)
