"""Unit tests for M2 Feedback API (A1-A8 + 429 rate limit + CORS + schema)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "functions" / "feedback_api"))

import main as feedback_main  # noqa: E402


class FakeDocSnapshot:
    def __init__(self, data: Optional[Dict[str, Any]]) -> None:
        self._data = data
        self.exists = data is not None

    def to_dict(self) -> Dict[str, Any]:
        return dict(self._data) if self._data is not None else {}


class FakeDocRef:
    def __init__(self, store: Dict[str, Dict[str, Any]], doc_id: str, fail: bool = False) -> None:
        self._store = store
        self._doc_id = doc_id
        self._fail = fail

    def get(self) -> FakeDocSnapshot:
        if self._fail:
            raise RuntimeError("Simulated Firestore outage")
        return FakeDocSnapshot(self._store.get(self._doc_id))

    def set(self, data: Dict[str, Any]) -> None:
        if self._fail:
            raise RuntimeError("Simulated Firestore outage")
        self._store[self._doc_id] = dict(data)


class FakeCollection:
    def __init__(self, store: Dict[str, Dict[str, Any]], fail: bool = False) -> None:
        self._store = store
        self._fail = fail

    def document(self, doc_id: str) -> FakeDocRef:
        return FakeDocRef(self._store, doc_id, fail=self._fail)


class FakeFirestoreClient:
    def __init__(self, fail: bool = False) -> None:
        self.collections: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.fail = fail

    def collection(self, name: str) -> FakeCollection:
        store = self.collections.setdefault(name, {})
        return FakeCollection(store, fail=self.fail)


class FakeRequest:
    def __init__(
        self,
        method: str = "POST",
        body: Any = None,
        headers: Optional[Dict[str, str]] = None,
        path: str = "/feedback",
        remote_addr: str = "203.0.113.10",
    ) -> None:
        self.method = method
        self._raw = body if isinstance(body, str) else (json.dumps(body) if body is not None else "")
        self.headers = headers or {}
        self.path = path
        self.remote_addr = remote_addr

    def get_data(self, cache: bool = False, as_text: bool = True) -> str:
        return self._raw


def make_handler(
    fail_db: bool = False,
    rate_limit_max: int = 5,
) -> tuple[feedback_main.FeedbackHandler, FakeFirestoreClient]:
    db = FakeFirestoreClient(fail=fail_db)
    repo = feedback_main.FeedbackRepository(db_client=db, rate_limit_max=rate_limit_max, rate_limit_window_seconds=60)
    handler = feedback_main.FeedbackHandler(
        repository=repo,
        allowed_origins=["https://portfolio.web.app", "http://localhost:8000"],
        ip_salt="unit-test-salt",
    )
    return handler, db


def test_a1_valid_submission_returns_201_and_stores_schema() -> None:
    handler, db = make_handler()
    req = FakeRequest(
        body={"name": "Nancy Verma", "email": "nancy@example.com", "message": "Great serverless design!"},
        headers={"Origin": "https://portfolio.web.app"},
    )
    body_str, status, headers = handler.handle(req)
    data = json.loads(body_str)

    assert status == 201
    assert headers["Access-Control-Allow-Origin"] == "https://portfolio.web.app"
    assert "message_id" in data
    assert data["status"] == "NEW"

    stored = db.collections["feedback"][data["message_id"]]
    assert stored["name"] == "Nancy Verma"
    assert stored["email"] == "nancy@example.com"
    assert stored["status"] == "NEW"
    assert stored["source_ip_hash"] != "203.0.113.10"
    assert len(stored["source_ip_hash"]) == 64
    assert "ttl" in stored


def test_a2_missing_field_returns_400() -> None:
    handler, _ = make_handler()
    req = FakeRequest(body={"name": "Nancy", "email": "nancy@example.com"})
    body_str, status, _ = handler.handle(req)
    assert status == 400
    assert "message" in json.loads(body_str)["error"].lower()


def test_a3_invalid_email_returns_400() -> None:
    handler, _ = make_handler()
    req = FakeRequest(body={"name": "Nancy", "email": "not-an-email", "message": "Hello"})
    _, status, _ = handler.handle(req)
    assert status == 400


def test_a4_oversized_message_1500_chars_returns_400() -> None:
    handler, _ = make_handler()
    req = FakeRequest(body={"name": "Nancy", "email": "nancy@example.com", "message": "a" * 1500})
    _, status, _ = handler.handle(req)
    assert status == 400


def test_a5_malformed_json_returns_400() -> None:
    handler, _ = make_handler()
    req = FakeRequest(body="{bad json")
    body_str, status, _ = handler.handle(req)
    assert status == 400
    assert "malformed json" in json.loads(body_str)["error"].lower()


def test_a6_script_injection_is_sanitised() -> None:
    handler, db = make_handler()
    req = FakeRequest(
        body={
            "name": "<b>Eve</b>",
            "email": "eve@example.com",
            "message": "<script>alert('xss')</script>Hello & welcome",
        }
    )
    body_str, status, _ = handler.handle(req)
    assert status == 201
    msg_id = json.loads(body_str)["message_id"]
    stored = db.collections["feedback"][msg_id]
    assert "<script>" not in stored["message"].lower()
    assert "alert(" not in stored["message"].lower()
    assert "<b>" not in stored["name"].lower()
    assert "Eve" in stored["name"]


def test_a7_cors_preflight_allowed_and_disallowed() -> None:
    handler, _ = make_handler()
    ok_req = FakeRequest(method="OPTIONS", headers={"Origin": "https://portfolio.web.app"})
    _, status, headers = handler.handle(ok_req)
    assert status == 204
    assert headers["Access-Control-Allow-Origin"] == "https://portfolio.web.app"

    bad_req = FakeRequest(method="OPTIONS", headers={"Origin": "https://evil.example.com"})
    _, bad_status, bad_headers = handler.handle(bad_req)
    assert bad_status == 403
    assert "Access-Control-Allow-Origin" not in bad_headers


def test_a8_database_failure_returns_500_and_logs(caplog: pytest.LogCaptureFixture) -> None:
    handler, _ = make_handler(fail_db=True)
    req = FakeRequest(body={"name": "Nancy", "email": "nancy@example.com", "message": "Test failure"})
    with caplog.at_level("ERROR", logger="feedback_api"):
        body_str, status, _ = handler.handle(req)
    assert status == 500
    assert "internal server error" in json.loads(body_str)["error"].lower()
    assert any("Failed to persist feedback" in rec.message for rec in caplog.records)


def test_rate_limit_returns_429_with_retry_after() -> None:
    handler, _ = make_handler(rate_limit_max=2)
    payload = {"name": "Nancy", "email": "nancy@example.com", "message": "Ping"}

    _, s1, _ = handler.handle(FakeRequest(body=payload, remote_addr="198.51.100.7"))
    _, s2, _ = handler.handle(FakeRequest(body=payload, remote_addr="198.51.100.7"))
    b3, s3, h3 = handler.handle(FakeRequest(body=payload, remote_addr="198.51.100.7"))

    assert (s1, s2, s3) == (201, 201, 429)
    assert "Retry-After" in h3
    assert "rate limit" in json.loads(b3)["error"].lower()


def test_validator_name_bounds() -> None:
    cleaned, err = feedback_main.Validator.validate_payload(
        {"name": "A", "email": "a@example.com", "message": "Hello"}
    )
    assert cleaned is None and err is not None
