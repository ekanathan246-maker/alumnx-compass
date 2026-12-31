import unittest
from unittest.mock import patch
from app import metrics, fuse_setup


class MetricsTests(unittest.TestCase):
    def test_local_failure(self):
        with patch.object(fuse_setup, "file") as file, patch.object(metrics._pool, "submit") as submit:
            file.exists.return_value = False
            metrics.measure("Gemini", True)(lambda: {})()
            submit.assert_not_called()
            row = next(s for s in metrics.snapshot()["stages"] if s["name"] == "Gemini")
            self.assertGreaterEqual(row["failures"], 1)

    def test_private(self):
        with patch.object(fuse_setup, "file"), patch.object(metrics, "credentials", return_value=("https://cloud.langfuse.com", ("public", "secret"))), patch.object(metrics._pool, "submit", side_effect=lambda f,*a: f(*a)), patch.object(metrics.httpx, "post") as post:
            post.return_value.status_code = 200
            post.return_value.content = b""
            child = metrics.measure("Gemini")(lambda x: x)
            metrics.measure("Answer pipeline")(child)("private text")
            body = post.call_args.kwargs["json"]
            self.assertNotIn("private text", str(body))
            self.assertNotIn("secret", str(body))
            parent, span = body["resourceSpans"][0]["scopeSpans"][0]["spans"]
            self.assertEqual(parent["traceId"], span["traceId"])
            self.assertEqual(parent["spanId"], span["parentSpanId"])
            self.assertEqual(metrics._last, parent["traceId"])

    def test_invalid_key_and_region(self):
        with self.assertRaises(ValueError):
            fuse_setup.config("EU", "wrong", "wrong")
        with self.assertRaises(KeyError):
            fuse_setup.config("https://example.com", "pk-lf-"+"a"*32, "sk-lf-"+"b"*32)

    def test_outage(self):
        with patch.object(fuse_setup,"file"), patch.object(metrics, "credentials", return_value=("https://cloud.langfuse.com", ("public","secret"))), patch.object(metrics._pool,"submit", side_effect=lambda f,*a:f(*a)), patch.object(metrics.httpx,"post",side_effect=TimeoutError):
            self.assertEqual(metrics.measure("Memory")(lambda:42)(),42)
            self.assertEqual(metrics.snapshot()["langfuse"], "Export failed")
