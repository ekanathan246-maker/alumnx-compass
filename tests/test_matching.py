import io
import unittest

from docx import Document

from app.careers import parse
from app.jobs_setup import validate
from app.matching import rank
from app.portal import resume, unpack


class Matching(unittest.TestCase):
    def test_sections(self):
        d = Document()
        for text in [
            "Projects",
            "Forecasting with sklearn",
            "Experience",
            "Junior Developer",
            "Education",
            "B.Tech",
            "Skills",
            "ReactJS, Postgres, JS, K8s",
        ]:
            d.add_paragraph(text)
        b = io.BytesIO()
        d.save(b)
        p = parse("sample.docx", b.getvalue())
        self.assertIn("scikit-learn", p.skills)
        self.assertIn("React", p.skills)
        self.assertNotIn("Java", p.skills)
        self.assertEqual(p.projects, ["Forecasting with sklearn"])
        self.assertEqual(p.education, ["B.Tech"])

    def test_evidence(self):
        p = {
            "projects": ["Built an API with PostgreSQL and Python"],
            "years_experience": 1,
        }
        jobs = [
            dict(
                title="Senior",
                url="https://example.org/a",
                skills="Python",
                experience="3+ years",
            ),
            dict(
                title="Junior",
                url="https://example.org/b",
                skills="Postgres, SQL",
                experience="1-2 years",
            ),
        ]
        cards = rank(jobs, p)
        self.assertEqual(cards[0]["title"], "Junior")
        self.assertEqual(cards[0]["coverage"], 71)
        self.assertEqual(cards[0]["unverified"], ["SQL"])
        self.assertIn("Built", cards[0]["evidence"][0]["evidence"])
        self.assertEqual(cards[1]["experience_gap"], 2)

    def test_unscored(self):
        self.assertIsNone(
            rank([dict(title="A", url="https://example.org")], {"skills": ["SQL"]})[0][
                "coverage"
            ]
        )

    def test_redact(self):
        result = resume(
            {
                "projects": [
                    "Python sample@example.com +91 98765 43210 https://example.org"
                ]
            }
        )
        self.assertEqual(result, "Projects: Python")

    def test_aliases(self):
        rows = unpack(
            '{"data":{"jobs":[{"jobTitle":"Role","jobLink":"https://example.org/job","description":"Uses JS and Python"}]}}'
        )
        item = rank(rows, {"skills": ["JavaScript"]})[0]
        self.assertEqual(item["coverage"], 50)
        self.assertEqual(item["skill_source"], "description mentions")

    def test_wrong_host(self):
        with self.assertRaises(ValueError):
            validate("https://api.alumnx.com.example.org/mcp/test")

    def test_insights(self):
        from app.matching import insights

        cards = [
            dict(unverified=["SQL", "SQL", "Docker"]),
            dict(unverified=["SQL", "Python"]),
        ]
        self.assertEqual(
            insights(cards)["recurring_skills"], [{"skill": "SQL", "jobs": 2}]
        )

    def test_portal_format(self):
        rows = unpack("""Here are jobs matching your resume:
1. **API Engineer** at Example
   Experience: 0-3 yrs | Location: Hyderabad, India | India | Skills: Python, SQL, Docker
   Apply: https://alumnx.com/jobs/example1

2. **Developer**
   Mode: hybrid | Location: Bengaluru | Experience: 2+ years
   Apply: https://alumnx.com/jobs/example2""")
        cards = rank(rows, dict(skills=["SQL", "Python"], years_experience=0))
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0]["coverage"], 67)
        self.assertEqual(cards[0]["unverified"], ["Docker"])
        self.assertEqual(cards[1]["mode"], "hybrid")
        self.assertIsNone(cards[1]["coverage"])
