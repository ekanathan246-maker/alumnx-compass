"""Private, nested OTLP/HTTP traces. Only predefined stage labels leave Compass."""
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from functools import wraps
from secrets import token_hex
from threading import Lock, BoundedSemaphore
from time import perf_counter_ns, time_ns

import httpx
from . import fuse_setup

_samples = defaultdict(lambda: deque(maxlen=100))
_lock = Lock()
_pool = ThreadPoolExecutor(max_workers=1)
_slots = BoundedSemaphore(16)
_delivery = "Waiting for activity"
_active = ContextVar("compass_trace", default=None)
benchmark = ContextVar("benchmark", default=None)
_last = None
_types = {"Candidate ranking": "span", "Job recommendations": "tool", "Answer pipeline": "chain", "Memory": "span",
          "Hybrid retrieval": "retriever", "Gemini": "generation"}


def credentials():
    try:
        return fuse_setup.read()
    except Exception:
        return None


def attribute(key, value):
    return {"key": key, "value": {"stringValue": value}}


def export(spans):
    global _delivery, _last
    try:
        cfg = credentials()
        if not cfg:
            return
        host, auth = cfg
        scope = {"scope": {"name": "compass"}, "spans": spans}
        resource = {"attributes": [attribute("service.name", "Compass")]}
        body = {"resourceSpans": [{"resource": resource, "scopeSpans": [scope]}]}
        response = httpx.post(host + "/api/public/otel/v1/traces", auth=auth,
                              json=body, timeout=8, trust_env=False)
        if response.status_code != 200:
            _delivery = f"Export failed (HTTP {response.status_code})"
            return
        partial = response.json().get("partialSuccess", {}) if response.content else {}
        if int(partial.get("rejectedSpans", 0)):
            _delivery = "Incomplete export"
            return
        _last = spans[0]["traceId"]
        _delivery = "Last export accepted"
    except Exception:
        _delivery = "Export failed"
    finally:
        _slots.release()


def measure(stage, empty_is_failure=False):
    def decorate(fn):
        @wraps(fn)
        def call(*args, **kwargs):
            global _delivery
            parent = _active.get()
            trace, parent_id, spans = parent or (token_hex(16), None, [])
            sid = token_hex(8)
            token = _active.set((trace, sid, spans))
            start, tick = time_ns(), perf_counter_ns()
            failed = True
            try:
                result = fn(*args, **kwargs)
                failed = empty_is_failure and not result
                audit = benchmark.get()
                if audit is not None and stage == "Hybrid retrieval":
                    audit["pages"] = [d["page"] for d in result]
                return result
            finally:
                elapsed = perf_counter_ns() - tick
                _active.reset(token)
                with _lock:
                    _samples[stage].append((elapsed / 1e6, failed))
                if stage in _types:
                    attrs = [attribute("langfuse.observation.type", _types[stage])]
                    span = dict(traceId=trace, spanId=sid, name=stage, kind=1,
                                startTimeUnixNano=str(start), endTimeUnixNano=str(start+elapsed),
                                status={"code": 2 if failed else 1}, attributes=attrs)
                    if parent_id:
                        span["parentSpanId"] = parent_id
                        spans.append(span)
                    else:
                        attrs.append(attribute("langfuse.trace.name", "Compass / " + stage))
                        spans.insert(0, span)
                        if benchmark.get() is not None:
                            benchmark.get()["id"] = trace
                        if fuse_setup.file.exists():
                            if _slots.acquire(blocking=False):
                                try:
                                    _pool.submit(export, spans)
                                except RuntimeError:
                                    _slots.release()
                            else:
                                _delivery = "Queue full"
        return call
    return decorate


def snapshot():
    with _lock:
        rows = []
        for name, values in _samples.items():
            times = sorted(t for t, _ in values)
            rows.append(dict(name=name, count=len(times), p95=round(times[(95*len(times)-1)//100], 1),
                             failures=sum(b for _, b in values)))
    status = _delivery if credentials() else ("Check keys" if fuse_setup.file.exists() else "Off")
    return dict(stages=rows, langfuse=status)
