"""Local SQLite-backed Firestore-compatible store for real end-to-end execution.

Implements the subset of the google.cloud.firestore.Client interface used by
`FeedbackRepository` (M2) and the Ops Dashboard (M3):
  - client.collection(name).document(doc_id).get()
  - client.collection(name).document(doc_id).set(data)
  - client.collection(name).select(fields).stream()

When running on GCP Cloud Run with `ENABLE_FIRESTORE=true`, the app uses the
real `google.cloud.firestore.Client`. Locally, this persists real data in
`local_data/cloudops_lab.db` so every requirement works end-to-end without AWS
or paid cloud credentials.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


def _json_default(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


class LocalDocSnapshot:
    def __init__(self, doc_id: str, data: Optional[Dict[str, Any]]) -> None:
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self) -> Dict[str, Any]:
        return dict(self._data) if self._data is not None else {}


class LocalDocRef:
    def __init__(self, client: "LocalFirestoreClient", collection: str, doc_id: str) -> None:
        self._client = client
        self._collection = collection
        self._doc_id = doc_id

    def get(self) -> LocalDocSnapshot:
        data = self._client._get_doc(self._collection, self._doc_id)
        return LocalDocSnapshot(self._doc_id, data)

    def set(self, data: Dict[str, Any]) -> None:
        self._client._set_doc(self._collection, self._doc_id, data)


class LocalCollection:
    def __init__(self, client: "LocalFirestoreClient", name: str) -> None:
        self._client = client
        self._name = name
        self._selected_fields: Optional[List[str]] = None

    def document(self, doc_id: str) -> LocalDocRef:
        return LocalDocRef(self._client, self._name, doc_id)

    def select(self, fields: Iterable[str]) -> "LocalCollection":
        clone = LocalCollection(self._client, self._name)
        clone._selected_fields = list(fields)
        return clone

    def stream(self) -> Iterable[LocalDocSnapshot]:
        rows = self._client._list_docs(self._name)
        for doc_id, data in rows:
            if self._selected_fields is not None:
                data = {k: data[k] for k in self._selected_fields if k in data}
            yield LocalDocSnapshot(doc_id, data)


class LocalFirestoreClient:
    """Thread-safe SQLite store mirroring the Firestore Native collection API."""

    def __init__(self, db_path: str | Path = "local_data/cloudops_lab.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    collection TEXT NOT NULL,
                    doc_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (collection, doc_id)
                )
                """
            )
            conn.commit()

    def _get_doc(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "SELECT payload FROM documents WHERE collection = ? AND doc_id = ?",
                (collection, doc_id),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return json.loads(row[0])

    def _set_doc(self, collection: str, doc_id: str, data: Dict[str, Any]) -> None:
        encoded = json.dumps(data, default=_json_default)
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (collection, doc_id, payload, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(collection, doc_id) DO UPDATE SET
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (collection, doc_id, encoded, now_iso),
            )
            conn.commit()

    def _list_docs(self, collection: str) -> List[tuple[str, Dict[str, Any]]]:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "SELECT doc_id, payload FROM documents WHERE collection = ? ORDER BY updated_at DESC",
                (collection,),
            )
            rows = cur.fetchall()
        return [(doc_id, json.loads(payload)) for doc_id, payload in rows]

    def collection(self, name: str) -> LocalCollection:
        return LocalCollection(self, name)

