"""HTTP API tests (FastAPI). Skips cleanly if fastapi/httpx aren't installed.

Runs under pytest, or standalone: `python tests/test_api.py`.
Forces the offline backend so no API key is required.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("NOVA_PROVIDER", "offline")

try:
    from fastapi.testclient import TestClient

    from novacell_assistant.api import app

    _CLIENT = TestClient(app)
    _AVAILABLE = True
except Exception as exc:  # fastapi/httpx not installed
    _CLIENT = None
    _AVAILABLE = False
    _IMPORT_ERROR = exc


def _require():
    if not _AVAILABLE:
        print(f"SKIP  (fastapi/httpx unavailable: {_IMPORT_ERROR})")
        return False
    return True


def test_healthz_reports_backend():
    if not _require():
        return
    body = _CLIENT.get("/healthz").json()
    assert body["status"] == "ok" and "backend" in body


def test_starters_returns_six_prompts():
    if not _require():
        return
    assert len(_CLIENT.get("/starters").json()["starters"]) == 6


def test_chat_answers_with_sources():
    if not _require():
        return
    r = _CLIENT.post("/chat", json={"message": "My eSIM won't activate after install"}).json()
    assert r["kind"] == "answer" and r["sources"]
    assert r["session_id"]


def test_feedback_and_unknown_session():
    if not _require():
        return
    sid = _CLIENT.post("/chat", json={"message": "how do I activate 4G"}).json()["session_id"]
    assert _CLIENT.post("/feedback", json={"session_id": sid, "helpful": True}).json()["status"] == "recorded"
    assert _CLIENT.post("/feedback", json={"session_id": "nope", "helpful": True}).status_code == 404


def test_sse_stream_shape():
    if not _require():
        return
    with _CLIENT.stream("POST", "/chat/stream", json={"message": "How do I turn on roaming?"}) as resp:
        assert resp.headers["content-type"].startswith("text/event-stream")
        types = []
        for line in resp.iter_lines():
            if line and line.startswith("data: "):
                types.append(json.loads(line[6:])["type"])
    assert types[0] == "meta" and types[-1] == "done" and "token" in types


def _run_standalone() -> int:
    if not _AVAILABLE:
        print(f"SKIP all API tests (fastapi/httpx unavailable: {_IMPORT_ERROR})")
        return 0
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL  {t.__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_run_standalone())
