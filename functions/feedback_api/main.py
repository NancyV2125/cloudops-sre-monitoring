"""CloudOps Portfolio Lab — Feedback API (Cloud Run functions 2nd gen, Python 3.12).

Implements POST /feedback and OPTIONS /feedback with:
- Strict CORS origin allowlist
- Server-side validation & HTML/script sanitisation
- Salted SHA-256 IP hashing (salt injected from Secret Manager)
- Per-IP-hash rate limiting stored in Firestore (HTTP 429)
- Firestore persistence with 180-day TTL timestamp
- Structured JSON logging for Cloud Logging
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, Optional, Tuple

try:
    import functions_framework
except ImportError:  # pragma: no cover - allows unit tests without functions-framework
    functions_framework = None  # type: ignore

logger = logging.getLogger("feedback_api")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
SCRIPT_BLOCK_REGEX = re.compile(r"<script\b[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)
STYLE_BLOCK_REGEX = re.compile(r"<style\b[^>]*>.*?</style>", re.IGNORECASE | re.DOTALL)
HTML_TAG_REGEX = re.compile(r"<[^>]+>")
CONTROL_CHAR_REGEX = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
FEEDBACK_COLLECTION = "feedback"
RATE_LIMIT_COLLECTION = "rate_limits"
TTL_DAYS = 180


def log_structured(severity: str, message: str, **fields: Any) -> None:
    """Emit a single-line JSON structured log compatible with Cloud Logging."""
    entry = {
        "severity": severity.upper(),
        "message": message,
        "component": "feedback-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    entry.update(fields)
    payload = json.dumps(entry, default=str)
    if severity.upper() in ("ERROR", "CRITICAL"):
        logger.error(payload)
    elif severity.upper() == "WARNING":
        logger.warning(payload)
    else:
        logger.info(payload)


def get_allowed_origins() -> list[str]:
    """Read comma-separated allowed CORS origins from environment."""
    raw = os.getenv("ALLOWED_ORIGINS", "")
    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return origins if origins else list(DEFAULT_ALLOWED_ORIGINS)


def hash_source_ip(ip_address: str, salt: Optional[str] = None) -> str:
    """Return a salted SHA-256 hex digest for a client IP address."""
    effective_salt = salt if salt is not None else os.getenv("IP_HASH_SALT", "")
    if not effective_salt:
        # Fallback only for isolated local tests; production injects secret from Secret Manager.
        effective_salt = "local-dev-salt-change-in-secret-manager"
    digest = hashlib.sha256(f"{effective_salt}:{ip_address.strip()}".encode("utf-8"))
    return digest.hexdigest()


class Validator:
    """Server-side validator and sanitiser for feedback payloads."""

    @staticmethod
    def sanitize_text(value: str, preserve_newlines: bool = False) -> str:
        """Remove script/style blocks, HTML tags, control chars, and escape residual HTML."""
        cleaned = SCRIPT_BLOCK_REGEX.sub("", value)
        cleaned = STYLE_BLOCK_REGEX.sub("", cleaned)
        cleaned = HTML_TAG_REGEX.sub("", cleaned)
        cleaned = CONTROL_CHAR_REGEX.sub("", cleaned)
        if not preserve_newlines:
            cleaned = re.sub(r"\s+", " ", cleaned)
        else:
            cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
            cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        cleaned = cleaned.strip()
        return html.escape(cleaned, quote=True)

    @classmethod
    def validate_payload(cls, payload: Any) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
        """Validate and sanitise name, email, and message fields.

        Returns (cleaned_data, error_message).
        """
        if not isinstance(payload, dict):
            return None, "Request body must be a JSON object."

        name_raw = payload.get("name")
        email_raw = payload.get("email")
        message_raw = payload.get("message")

        if not isinstance(name_raw, str) or not name_raw.strip():
            return None, "Field 'name' is required and must be a non-empty string."
        if not isinstance(email_raw, str) or not email_raw.strip():
            return None, "Field 'email' is required and must be a non-empty string."
        if not isinstance(message_raw, str) or not message_raw.strip():
            return None, "Field 'message' is required and must be a non-empty string."

        # Check raw lengths before sanitisation so oversized payloads are always rejected.
        if len(message_raw.strip()) > 1000:
            return None, "Field 'message' must not exceed 1000 characters."

        name_clean = cls.sanitize_text(name_raw, preserve_newlines=False)
        email_clean = email_raw.strip().lower()
        message_clean = cls.sanitize_text(message_raw, preserve_newlines=True)

        if len(name_clean) < 2 or len(name_clean) > 80:
            return None, "Field 'name' must be between 2 and 80 characters."

        if len(email_clean) > 254 or not EMAIL_REGEX.match(email_clean):
            return None, "Field 'email' must be a valid email address."

        if len(message_clean) < 1 or len(message_clean) > 1000:
            return None, "Field 'message' must be between 1 and 1000 characters."

        return {
            "name": name_clean,
            "email": email_clean,
            "message": message_clean,
        }, None


class FeedbackRepository:
    """Firestore repository handling rate limiting and feedback persistence."""

    def __init__(
        self,
        db_client: Any,
        collection_name: str = FEEDBACK_COLLECTION,
        rate_limit_collection: str = RATE_LIMIT_COLLECTION,
        rate_limit_max: int = 5,
        rate_limit_window_seconds: int = 60,
    ) -> None:
        self.db = db_client
        self.collection_name = collection_name
        self.rate_limit_collection = rate_limit_collection
        self.rate_limit_max = rate_limit_max
        self.rate_limit_window_seconds = rate_limit_window_seconds

    def check_and_increment_rate_limit(
        self,
        source_ip_hash: str,
        now_ts: Optional[int] = None,
    ) -> Tuple[bool, int]:
        """Fixed-window per-IP-hash rate limit stored in Firestore.

        Returns (allowed, retry_after_seconds).
        """
        current = int(now_ts if now_ts is not None else time.time())
        window_start = current - (current % self.rate_limit_window_seconds)
        retry_after = max(1, (window_start + self.rate_limit_window_seconds) - current)
        doc_id = f"{source_ip_hash}_{window_start}"
        doc_ref = self.db.collection(self.rate_limit_collection).document(doc_id)

        snapshot = doc_ref.get()
        count = 0
        if getattr(snapshot, "exists", False):
            data = snapshot.to_dict() or {}
            count = int(data.get("count", 0))

        if count >= self.rate_limit_max:
            return False, retry_after

        expires_at = datetime.fromtimestamp(
            window_start + self.rate_limit_window_seconds + 3600,
            tz=timezone.utc,
        )
        doc_ref.set(
            {
                "source_ip_hash": source_ip_hash,
                "window_start": window_start,
                "count": count + 1,
                "ttl": expires_at,
            }
        )
        return True, 0

    def save_feedback(
        self,
        name: str,
        email: str,
        message: str,
        source_ip_hash: str,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Persist a validated feedback document with UUID v4 ID and 180-day TTL."""
        created_dt = now_utc or datetime.now(timezone.utc)
        ttl_dt = created_dt + timedelta(days=TTL_DAYS)
        message_id = str(uuid.uuid4())

        document = {
            "message_id": message_id,
            "name": name,
            "email": email,
            "message": message,
            "created_at": created_dt.isoformat(),
            "status": "NEW",
            "source_ip_hash": source_ip_hash,
            "ttl": ttl_dt,
        }

        self.db.collection(self.collection_name).document(message_id).set(document)
        return document


class FeedbackHandler:
    """HTTP controller orchestrating CORS, validation, rate limiting, and storage."""

    def __init__(
        self,
        repository: FeedbackRepository,
        allowed_origins: Optional[list[str]] = None,
        ip_salt: Optional[str] = None,
    ) -> None:
        self.repository = repository
        self.allowed_origins = (
            [o.rstrip("/") for o in allowed_origins]
            if allowed_origins is not None
            else get_allowed_origins()
        )
        self.ip_salt = ip_salt

    def _cors_headers(self, origin: Optional[str]) -> Dict[str, str]:
        headers = {
            "Vary": "Origin",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Accept",
            "Access-Control-Max-Age": "3600",
            "X-Content-Type-Options": "nosniff",
        }
        if origin and origin.rstrip("/") in self.allowed_origins:
            headers["Access-Control-Allow-Origin"] = origin.rstrip("/")
        return headers

    @staticmethod
    def _extract_client_ip(request: Any) -> str:
        forwarded_for = (request.headers.get("X-Forwarded-For") or "").strip()
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        return getattr(request, "remote_addr", None) or "0.0.0.0"

    def handle(self, request: Any) -> Tuple[str, int, Dict[str, str]]:
        """Handle incoming HTTP request and return (json_body, status_code, headers)."""
        origin = request.headers.get("Origin")
        headers = self._cors_headers(origin)
        headers["Content-Type"] = "application/json; charset=utf-8"

        method = (getattr(request, "method", "") or "").upper()

        # Handle CORS preflight
        if method == "OPTIONS":
            if origin and origin.rstrip("/") not in self.allowed_origins:
                return json.dumps({"error": "Origin not allowed."}), 403, headers
            return "", 204, headers

        if method != "POST":
            headers["Allow"] = "POST, OPTIONS"
            return json.dumps({"error": "Method not allowed. Use POST or OPTIONS."}), 405, headers

        # Optional test-injection path check
        path = (getattr(request, "path", "/") or "/").rstrip("/")
        if path not in ("", "/", "/feedback"):
            return json.dumps({"error": "Not found."}), 404, headers

        # Parse JSON body safely
        try:
            raw_data = request.get_data(cache=False, as_text=True)
            if not raw_data or not raw_data.strip():
                raise ValueError("Empty request body.")
            payload = json.loads(raw_data)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            log_structured("WARNING", "Malformed JSON payload rejected", error=str(exc))
            return json.dumps({"error": "Malformed JSON payload."}), 400, headers

        # Validate & sanitise
        cleaned, validation_error = Validator.validate_payload(payload)
        if validation_error or cleaned is None:
            log_structured("WARNING", "Validation failed", reason=validation_error)
            return json.dumps({"error": validation_error}), 400, headers

        # Hash client IP with salt from Secret Manager
        client_ip = self._extract_client_ip(request)
        ip_hash = hash_source_ip(client_ip, salt=self.ip_salt)

        # Rate limit & persist
        try:
            allowed, retry_after = self.repository.check_and_increment_rate_limit(ip_hash)
            if not allowed:
                headers["Retry-After"] = str(retry_after)
                log_structured(
                    "WARNING",
                    "Rate limit exceeded",
                    source_ip_hash=ip_hash[:12],
                    retry_after=retry_after,
                )
                return (
                    json.dumps(
                        {
                            "error": "Rate limit exceeded. Please try again later.",
                            "retry_after_seconds": retry_after,
                        }
                    ),
                    429,
                    headers,
                )

            saved = self.repository.save_feedback(
                name=cleaned["name"],
                email=cleaned["email"],
                message=cleaned["message"],
                source_ip_hash=ip_hash,
            )
        except Exception as exc:  # noqa: BLE001
            log_structured(
                "ERROR",
                "Failed to persist feedback to Firestore",
                error_type=type(exc).__name__,
                error=str(exc),
                source_ip_hash=ip_hash[:12],
            )
            return (
                json.dumps({"error": "Internal server error. Please try again later."}),
                500,
                headers,
            )

        log_structured(
            "INFO",
            "Feedback stored successfully",
            message_id=saved["message_id"],
            source_ip_hash=ip_hash[:12],
        )
        return (
            json.dumps(
                {
                    "message": "Feedback submitted successfully.",
                    "message_id": saved["message_id"],
                    "created_at": saved["created_at"],
                    "status": saved["status"],
                }
            ),
            201,
            headers,
        )


_singleton_handler: Optional[FeedbackHandler] = None


def _build_default_handler() -> FeedbackHandler:
    from google.cloud import firestore  # imported lazily for fast unit tests

    database_id = os.getenv("FIRESTORE_DATABASE_ID", "(default)")
    db_client = firestore.Client(database=database_id)
    rate_max = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5"))
    rate_window = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    repo = FeedbackRepository(
        db_client=db_client,
        rate_limit_max=rate_max,
        rate_limit_window_seconds=rate_window,
    )
    return FeedbackHandler(repository=repo, allowed_origins=get_allowed_origins())


def get_handler(factory: Optional[Callable[[], FeedbackHandler]] = None) -> FeedbackHandler:
    """Return a cached FeedbackHandler instance."""
    global _singleton_handler
    if _singleton_handler is None:
        _singleton_handler = factory() if factory else _build_default_handler()
    return _singleton_handler


def _entry(request: Any) -> Tuple[str, int, Dict[str, str]]:
    """Cloud Run functions HTTP entry point."""
    handler = get_handler()
    return handler.handle(request)


if functions_framework is not None:
    feedback_http = functions_framework.http(_entry)
else:
    feedback_http = _entry

