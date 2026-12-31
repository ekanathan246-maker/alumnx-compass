import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.benchmark import grade
from app.evaluation import join


class EvaluationTests(unittest.TestCase):
    def test_equivalent_duration(self):
        case = ("Duration?",17,"2 to 3 minutes")
        docs = [dict(page=17,quote="2 to 3 minutes",body="Allow 2 to 3 minutes.")]
        row = grade(case,"Between 2 and 3 minutes.",docs,0,True,[1,2,3,4,17])
        self.assertTrue(row["grounded"] and row["retrieval"])
        row = grade(case,"5 minutes",docs,0,True,[1,2,3,4,5,17])
        self.assertFalse(row["grounded"] or row["retrieval"])

    def test_unknowns_and_errors(self):
        for success,gap,expected in ((True,1,False),(True,0,True),(False,0,None)):
            g = grade(("Unknown",None,None),"",[],gap,success,[])
            self.assertIs(g.get("hallucination"),expected)
            self.assertNotIn("grounded",g)

    def test_linking(self):
        root = dict(traceId="1"*32,id="a",parentObservationId=None,name="Answer pipeline",
                    level="DEFAULT",startTime="2026-12-30T00:00:00Z",endTime="2026-12-30T00:00:02Z")
        child = dict(root,id="b",parentObservationId="a",name="Gemini",level="ERROR")
        rows = join([root,child,child,dict(child,traceId="2"*32)], [dict(id="3"*32)])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["ms"],2000)
        self.assertTrue(rows[0]["error"])
        self.assertEqual(len(rows[0]["stages"]),2)
        self.assertIsNone(rows[0]["grade"])

    @patch.dict(os.environ,dict(COMPASS_MODE="local",DATABASE_URL=""))
    def test_desktop_only(self):
        c=TestClient(app)
        for who in ("student","admin"):
            h={"Authorization":"Bearer "+who}
            self.assertEqual(c.get("/v1/admin/evaluations",headers=h).status_code,403)
            self.assertEqual(c.post("/v1/admin/evaluations/run",headers=h).status_code,403)


    @patch.dict(os.environ,dict(COMPASS_MODE="local",DATABASE_URL=""))
    def test_desktop_permissions(self):
        with patch.object(app.state,'desktop',True,create=True), patch('app.evaluation.launch',return_value={'running':True}) as launch:
            c = TestClient(app)
            url = '/v1/admin/evaluations/run'
            self.assertEqual(c.post(url,headers={'Authorization':'Bearer student'}).status_code,403)
            launch.assert_not_called()
            self.assertEqual(c.post(url,headers={'Authorization':'Bearer admin'}).status_code,202)
            launch.assert_called_once()
