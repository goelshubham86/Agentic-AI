"""Persistent execution lock stored in Cloud Storage.

Cloud SQL is stopped between runs, so the lock cannot live only in PostgreSQL.
GCS object generation preconditions provide compare-and-swap semantics.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass
from typing import Any

from google.api_core.exceptions import NotFound, PreconditionFailed
from google.cloud import storage


LOCK_BLOB = "locks/execution.lock"
STATE_BLOB = "state/controller_state.json"


class LockError(RuntimeError):
    pass


@dataclass
class LockHandle:
    holder_id: str
    generation: int
    acquired_at: float
    expires_at: float


class ExecutionLock:
    def __init__(
        self,
        bucket_name: str,
        ttl_seconds: int = 3900,
        storage_client: Any | None = None,
        clock=time.time,
    ) -> None:
        self.bucket_name = bucket_name
        self.ttl_seconds = ttl_seconds
        self._client = storage_client
        self._clock = clock

    @property
    def client(self) -> storage.Client:
        if self._client is None:
            self._client = storage.Client()
        return self._client

    def acquire(self, job_name: str) -> LockHandle:
        holder_id = str(uuid.uuid4())
        now = self._clock()
        payload = {
            "holder_id": holder_id,
            "job_name": job_name,
            "acquired_at": now,
            "expires_at": now + self.ttl_seconds,
        }
        bucket = self.client.bucket(self.bucket_name)
        blob = bucket.blob(LOCK_BLOB)

        existing = self._read_lock(blob)
        if existing and existing.get("expires_at", 0) > now:
            raise LockError(
                f"Execution already in progress for job {existing.get('job_name')}"
            )

        try:
            if existing:
                blob.upload_from_string(
                    json.dumps(payload),
                    content_type="application/json",
                    if_generation_match=blob.generation,
                )
            else:
                blob.upload_from_string(
                    json.dumps(payload),
                    content_type="application/json",
                    if_generation_match=0,
                )
        except PreconditionFailed as exc:
            raise LockError("Failed to acquire execution lock; another run is active") from exc

        blob.reload()
        return LockHandle(
            holder_id=holder_id,
            generation=blob.generation,
            acquired_at=now,
            expires_at=payload["expires_at"],
        )

    def release(self, handle: LockHandle) -> None:
        bucket = self.client.bucket(self.bucket_name)
        blob = bucket.blob(LOCK_BLOB)
        current = self._read_lock(blob)
        if not current:
            return
        if current.get("holder_id") != handle.holder_id:
            raise LockError("Refusing to release a lock owned by another execution")
        blob.delete(if_generation_match=handle.generation)

    def write_state(self, state: dict[str, Any]) -> None:
        bucket = self.client.bucket(self.bucket_name)
        blob = bucket.blob(STATE_BLOB)
        blob.upload_from_string(json.dumps(state), content_type="application/json")

    def read_state(self) -> dict[str, Any]:
        bucket = self.client.bucket(self.bucket_name)
        blob = bucket.blob(STATE_BLOB)
        try:
            return json.loads(blob.download_as_text())
        except NotFound:
            return {}

    def _read_lock(self, blob: storage.Blob) -> dict[str, Any] | None:
        try:
            blob.reload()
            return json.loads(blob.download_as_text())
        except NotFound:
            return None
