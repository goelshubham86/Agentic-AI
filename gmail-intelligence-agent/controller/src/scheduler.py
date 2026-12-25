"""n8n webhook invocation and durable completion polling."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from config import JOB_WEBHOOKS, Settings
from db import Database

logger = logging.getLogger("gmail-intel-controller")

# n8n /health can return 200 before production webhooks are registered.
WEBHOOK_READY_TIMEOUT_SECONDS = 180
WEBHOOK_RETRY_INTERVAL_SECONDS = 5
RETRYABLE_WEBHOOK_STATUSES = {404, 502, 503, 504}


class WorkflowError(RuntimeError):
    pass


class N8NClient:
    def __init__(self, settings: Settings, timeout: float = 30.0) -> None:
        self.settings = settings
        self.timeout = timeout

    def health(self) -> bool:
        url = f"{self.settings.n8n_base_url}/health"
        try:
            response = httpx.get(url, timeout=self.timeout)
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    def wait_until_healthy(self, timeout_seconds: int = 180, interval: int = 5) -> None:
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            if self.health():
                return
            time.sleep(interval)
        raise WorkflowError("n8n did not become healthy before timeout")

    def trigger(
        self,
        job_name: str,
        execution_id: str,
        ready_timeout_seconds: int = WEBHOOK_READY_TIMEOUT_SECONDS,
        interval: int = WEBHOOK_RETRY_INTERVAL_SECONDS,
    ) -> dict[str, Any]:
        path = JOB_WEBHOOKS.get(job_name)
        if not path:
            raise WorkflowError(f"Unknown job {job_name}")
        url = f"{self.settings.n8n_base_url}{path}"
        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Secret": self.settings.webhook_auth_secret,
        }
        payload = {
            "execution_id": execution_id,
            "job": job_name,
            "dry_run": self.settings.dry_run,
            "operating_mode": self.settings.operating_mode,
            "ai_provider": self.settings.ai_provider,
        }
        deadline = time.time() + ready_timeout_seconds
        last_error = "n8n webhook was not attempted"
        attempt = 0
        while time.time() < deadline:
            attempt += 1
            try:
                response = httpx.post(url, json=payload, headers=headers, timeout=60.0)
            except httpx.HTTPError as exc:
                last_error = f"n8n webhook request failed: {exc}"
                logger.info(
                    "n8n_webhook_retry job=%s execution_id=%s attempt=%s error=%s",
                    job_name,
                    execution_id,
                    attempt,
                    last_error,
                )
                time.sleep(interval)
                continue
            if response.status_code in RETRYABLE_WEBHOOK_STATUSES:
                last_error = (
                    f"n8n webhook failed with HTTP {response.status_code}: {response.text[:300]}"
                )
                logger.info(
                    "n8n_webhook_retry job=%s execution_id=%s attempt=%s status=%s",
                    job_name,
                    execution_id,
                    attempt,
                    response.status_code,
                )
                time.sleep(interval)
                continue
            if response.status_code >= 400:
                raise WorkflowError(
                    f"n8n webhook failed with HTTP {response.status_code}: {response.text[:300]}"
                )
            try:
                return response.json()
            except ValueError:
                return {"status": "accepted", "raw": response.text[:300]}
        raise WorkflowError(
            f"n8n webhook did not become ready before timeout: {last_error}"
        )

    def wait_for_completion(
        self,
        database: Database,
        execution_id: str,
        timeout_seconds: int,
        interval: int = 10,
    ) -> dict[str, Any]:
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            record = database.get_execution(execution_id)
            if record and record.get("status") in {"success", "failed"}:
                return record
            time.sleep(interval)
        raise WorkflowError(f"Workflow {execution_id} did not finish before timeout")
