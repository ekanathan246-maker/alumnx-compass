"""Send one synthetic question and verify its four linked Langfuse observations."""
import os
import time

import httpx
from fastapi.testclient import TestClient
from . import metrics
from .auth import user
from .db import local, uid
from .main import app


def run():
    cfg = metrics.credentials()
    if not cfg:
        raise SystemExit("Run Connect Langfuse.cmd and save your project keys first.")
    host, auth = cfg
    if local() or not all(os.getenv(k) for k in ("DATABASE_URL","GEMINI_API_KEY","GEMINI_MODEL")):
        raise SystemExit("Configure Supabase and Gemini in Connect Compass first.")
    with httpx.Client(base_url=host+"/api/public/", auth=auth, trust_env=False, timeout=10) as api:
        check = api.get("v2/observations", params={"traceId":uid().replace("-",""),"fields":"core","limit":1})
        if check.status_code != 200:
            raise SystemExit(f"Langfuse read check returned HTTP {check.status_code}. Check the region and project key permissions.")
        print("Langfuse project access verified.")
        owner = "test-"+uid()
        app.dependency_overrides[user] = lambda: owner
        try:
            with TestClient(app, raise_server_exceptions=False) as client:
                base = "/v1/conversations"
                create = client.post(base, json={"title":"Compass trace verification"})
                if create.status_code != 201:
                    raise SystemExit("Supabase test conversation could not be created.")
                path = base+"/"+create.json()["id"]
                try:
                    reply = client.post(path+"/messages", json={"text":"Who founded Alumnx AI Labs?", "request_id":uid()})
                    if reply.status_code != 200:
                        raise SystemExit(f"Answer request failed (HTTP {reply.status_code}).")
                    row = reply.json()
                    success = any(e["status"]=="ok" for e in row["events"])
                    cited = any(e.get("quote") for e in row["evidence"])
                    print("Gemini succeeded:",success,"Source quote present:",cited)
                finally:
                    if client.delete(path).status_code != 204:
                        raise SystemExit("Synthetic conversation cleanup failed.")
        finally:
            app.dependency_overrides.pop(user,None)
        metrics._pool.submit(lambda: None).result(timeout=20)
        trace = metrics._last
        if not trace:
            raise SystemExit(metrics.snapshot()["langfuse"])
        print("Trace ID",trace,flush=True)
        for delay in (1,2,4,8,12,15):
            time.sleep(delay)
            res = api.get("v2/observations",params={"traceId":trace,"fields":"core,basic"})
            if res.status_code != 200:
                raise SystemExit(f"Read-back returned HTTP {res.status_code}.")
            rows = {r["name"]:r for r in res.json()["data"] if r.get("traceId")==trace}
            if set(metrics._types).issubset(rows):
                root = rows["Answer pipeline"]["id"]
                if not all(rows[k].get("parentObservationId")==root for k in metrics._types if k!="Answer pipeline"):
                    raise SystemExit("Four stages found but parent links could not be verified.")
                print("Langfuse verified the answer, memory, retrieval and Gemini spans.")
                if not (success and cited):
                    raise SystemExit("Trace verified. Gemini or source verification needs attention.")
                return
        raise SystemExit("Export accepted. Four stages could not be confirmed before timeout.")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        raise SystemExit("Check failed: "+type(exc).__name__+". No credentials printed.") from None
