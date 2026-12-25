"""Cloud SQL Admin API helpers for on-demand start and stop."""

from __future__ import annotations

import time
from typing import Any, Callable

from googleapiclient import discovery
from googleapiclient.errors import HttpError


class CloudSQLError(RuntimeError):
    pass


class CloudSQLManager:
    def __init__(
        self,
        project_id: str,
        instance_name: str,
        poll_interval_seconds: int = 10,
        start_timeout_seconds: int = 600,
        client: Any | None = None,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.project_id = project_id
        self.instance_name = instance_name
        self.poll_interval_seconds = poll_interval_seconds
        self.start_timeout_seconds = start_timeout_seconds
        self._client = client
        self._sleep = sleeper
        self._clock = clock

    @property
    def client(self) -> Any:
        if self._client is None:
            self._client = discovery.build("sqladmin", "v1beta4", cache_discovery=False)
        return self._client

    def get_instance(self) -> dict[str, Any]:
        try:
            return (
                self.client.instances()
                .get(project=self.project_id, instance=self.instance_name)
                .execute()
            )
        except HttpError as exc:
            raise CloudSQLError(f"Failed to read Cloud SQL instance: {exc}") from exc

    def get_state(self) -> str:
        return str(self.get_instance().get("state", "UNKNOWN"))

    def get_activation_policy(self) -> str:
        settings = self.get_instance().get("settings") or {}
        return str(settings.get("activationPolicy", "UNKNOWN"))

    def start(self) -> None:
        self._patch_activation_policy("ALWAYS")

    def stop(self) -> None:
        self._patch_activation_policy("NEVER")

    def wait_until_runnable(self) -> dict[str, Any]:
        deadline = self._clock() + self.start_timeout_seconds
        last_state = "UNKNOWN"
        while self._clock() < deadline:
            instance = self.get_instance()
            last_state = str(instance.get("state", "UNKNOWN"))
            if last_state == "RUNNABLE":
                return instance
            if last_state in {"FAILED", "SUSPENDED"}:
                raise CloudSQLError(f"Cloud SQL entered terminal state {last_state}")
            self._sleep(self.poll_interval_seconds)
        raise CloudSQLError(
            f"Timed out waiting for Cloud SQL to become RUNNABLE; last state={last_state}"
        )

    def ensure_started(self) -> dict[str, Any]:
        instance = self.get_instance()
        state = str(instance.get("state", "UNKNOWN"))
        policy = str((instance.get("settings") or {}).get("activationPolicy", "UNKNOWN"))
        if state == "RUNNABLE" and policy == "ALWAYS":
            return instance
        self.start()
        return self.wait_until_runnable()

    def _patch_activation_policy(self, policy: str) -> None:
        body = {"settings": {"activationPolicy": policy}}
        try:
            operation = (
                self.client.instances()
                .patch(
                    project=self.project_id,
                    instance=self.instance_name,
                    body=body,
                )
                .execute()
            )
        except HttpError as exc:
            raise CloudSQLError(f"Failed to set activationPolicy={policy}: {exc}") from exc
        self._wait_for_operation(operation.get("name"))

    def _wait_for_operation(self, operation_name: str | None) -> None:
        if not operation_name:
            return
        deadline = self._clock() + self.start_timeout_seconds
        while self._clock() < deadline:
            operation = (
                self.client.operations()
                .get(project=self.project_id, operation=operation_name)
                .execute()
            )
            status = operation.get("status")
            if status == "DONE":
                if operation.get("error"):
                    raise CloudSQLError(f"Cloud SQL operation failed: {operation['error']}")
                return
            self._sleep(self.poll_interval_seconds)
        raise CloudSQLError(f"Timed out waiting for Cloud SQL operation {operation_name}")
