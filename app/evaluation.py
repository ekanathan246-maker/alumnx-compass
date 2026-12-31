"""Join only Compass spans to local benchmark evidence. Never fetch chat inputs."""
import json
import re
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import HTTPException
from . import metrics

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / ".evaluation.json"
CACHE = ROOT / ".evaluation-cloud.json"
lock = threading.Lock()
runner = None



def observations(client):
    rows = []
    params = dict(fields="core,basic",limit=100)
    for _ in range(5):
        r = client.get("v2/observations",params=params)
        r.raise_for_status()
        page = r.json()
        for item in page["data"]:
            if item.get("name") in metrics._types and item.get("endTime"):
                rows.append({k:item.get(k) for k in ("name","traceId","parentObservationId","id","level","startTime","endTime","projectId")})
        cursor = (page.get("meta") or {}).get("cursor")
        if not cursor or cursor==params.get("cursor"):
            break
        params["cursor"] = cursor
    return rows


def join(rows, labels):
    grades = {v["id"]:v for v in labels}
    grouped = {}
    for item in rows:
        if re.fullmatch("[0-9a-f]{32}",item.get("traceId") or ""):
            grouped.setdefault(item["traceId"],{})[item["id"]] = item
    results = []
    for tid, group in grouped.items():
        root = next((x for x in group.values() if x["name"] in ("Answer pipeline","Job recommendations") and not x["parentObservationId"]),None)
        if not root:
            continue
        start = datetime.fromisoformat(root["startTime"])
        stages = []
        for x in sorted(group.values(),key=lambda x:(x["parentObservationId"] is not None,x["startTime"])):
            if x!=root and x["parentObservationId"]!=root["id"]:
                continue
            t = datetime.fromisoformat(x["startTime"])
            ms = (datetime.fromisoformat(x["endTime"])-t).total_seconds()*1000
            stages.append(dict(name=x["name"], ms=round(ms,1), offset=round((t-start).total_seconds()*1000,1),
                               error=x["level"]=="ERROR"))
        grade = grades.get(tid,{})
        results.append(dict(id=tid, start=root["startTime"], stages=stages,
                            kind=grade.get("kind","jobs" if root["name"]=="Job recommendations" else "qa"),
                            ms=next(s["ms"] for s in stages if s["name"]==root["name"]),
                            error=any(s["error"] for s in stages) or grade.get("status")=="error",
                            grade=grade or None))
    return sorted(results,key=lambda x:x["start"],reverse=True)


def dashboard(refresh=False):
    cfg = metrics.credentials()
    if not cfg:
        raise HTTPException(503,"Connect Langfuse to view evaluations.")
    host,auth=cfg
    import hashlib
    key=hashlib.sha256((host+auth[0]).encode()).hexdigest()
    now=datetime.now(timezone.utc)
    with lock:
        cache=json.loads(CACHE.read_text()) if CACHE.exists() else {}
        if cache.get("key")!=key:
            cache={}
        stale=False
        if refresh or not cache or (now-datetime.fromisoformat(cache["at"])).total_seconds()>90:
            try:
                with httpx.Client(base_url=host+"/api/public/",auth=auth,trust_env=False,timeout=12) as client:
                    items=observations(client)
                cache=dict(key=key,at=now.isoformat(),rows=items)
                tmp=CACHE.with_suffix(".tmp")
                tmp.write_text(json.dumps(cache))
                tmp.replace(CACHE)
            except (httpx.HTTPError,ValueError,KeyError):
                if not cache:
                    raise HTTPException(503,"Langfuse unavailable. Check the region and read permissions.")
                stale=True
    labels=json.loads(LABELS.read_text()) if LABELS.exists() else []
    rows=cache["rows"]
    traces=join(rows,labels)
    project=rows[0]["projectId"] if rows else ""
    link=host+"/project/"+project+"/traces" if re.fullmatch("[a-zA-Z0-9_-]+",project) else host
    ids={r["id"] for r in traces}
    latest=next((g["batch"] for g in reversed(labels) if g["kind"]!="jobs"),None)
    comparison=next((g["batch"] for g in reversed(labels) if g.get("comparison")),None)
    unlinked=sum(1 for g in labels if g["id"] not in ids)
    missing=sum(1 for g in labels if g["batch"]==latest and g["id"] not in ids)
    return dict(traces=traces, at=cache["at"], stale=stale, url=link, missing=missing,latest=latest,comparison=comparison,unlinked=unlinked, **status())


def status():
    return dict(running=bool(runner and runner.poll() is None),
                failed=bool(runner and runner.poll() not in (None,0)))


def launch():
    global runner
    with lock:
        if status()["running"]:
            raise HTTPException(409,"A benchmark is already running.")
        runner=subprocess.Popen([sys.executable,"-m","app.benchmark"],cwd=ROOT,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    return status()
