import unittest
from unittest.mock import Mock
from app.matching import rank, score
from app.portal import unpack, arguments, RESUME


class RankingTests(unittest.TestCase):
    def test_alias_and_alternative(self):
        card=score(dict(skills=["JavaScript / TypeScript","React.js","CI/CD","Java"]),
                   dict(skills=["ReactJS","TypeScript","CI"]))
        self.assertEqual(card["coverage"],50)
        self.assertEqual(card["unverified"],["CI/CD","Java"])

    def test_project_priority(self):
        card=score(dict(skills=["Python"]),dict(skills=["Python"],projects=["Built a Python pipeline"]))
        self.assertEqual(card["evidence"][0]["evidence"],"Built a Python pipeline")

    def test_role_tie(self):
        rows=[dict(title="Backend Engineer",url="https://example.org/a",skills="SQL, Python"),
              dict(title="Data Analyst",url="https://example.org/b",skills="SQL, Python")]
        cards=rank(rows,dict(skills=["SQL","Tableau","Pandas"]),recommendations=True)
        self.assertEqual(cards[0]["title"],"Data Analyst")
        self.assertEqual([c["coverage"] for c in cards],[50,50])

    def test_skip_zero_for_resume_only(self):
        rows=[dict(title="Designer",url="https://example.org/a",skills="Figma")]
        self.assertEqual(rank(rows,dict(skills=["Python"]),recommendations=True),[])
        self.assertEqual(len(rank(rows,dict(skills=["Python"]))),1)

    def test_profile_minimum(self):
        rows=[dict(title="Engineer",url="https://example.org/a",skills="Azure",experience="1-3 years")]
        self.assertFalse(rank(rows,dict(skills=["Java"],years_experience=1),recommendations=True))

    def test_conflicting_seniority(self):
        rows=[dict(title="Senior AI Engineer",url="https://example.org/a",skills="Python",experience="Fresher"),
              dict(title="AI Intern",url="https://example.org/b",skills="Python",experience="Fresher")]
        cards=rank(rows,dict(skills=["Python"],years_experience=1))
        self.assertEqual(cards[0]["title"],"AI Intern")
        self.assertIn("Senior title",str(cards[1]["ranking_notes"]))

    def test_limit_negotiated(self):
        tool=Mock()
        tool.name=RESUME
        tool.model_dump.return_value={"inputSchema":{"properties":{"resumeText":{"type":"string"},"topN":{"maximum":40}}}}
        self.assertEqual(arguments(tool,"Python"),{"resumeText":"Python","topN":40})
        self.assertEqual(unpack('No active jobs found matching "Excel".'),[])
