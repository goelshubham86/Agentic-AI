"""Cloud SQL lifecycle controller and provider-independent AI gateway."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import time
import uuid
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from ai.provider_factory import ConfigurationError, create_provider
from approval_page import APPROVAL_PAGE
from approval_sync import sync_all_recommendations, sync_job_recommendations
from auth import candidate_audiences, verify_scheduler_oidc, verify_webhook_secret
from cloud_sql import CloudSQLError, CloudSQLManager
from config import JOB_WEBHOOKS, load_settings
from db import Database
from execution_lock import ExecutionLock, LockError
from firestore_store import ApprovalStore
from scheduler import N8NClient, WorkflowError

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("gmail-intel-controller")

app = FastAPI(title="Gmail Intelligence Controller", version="1.0.0")


class RunRequest(BaseModel):
    job: str = Field(default="intelligence")


class AIRequest(BaseModel):
    payload: dict[str, Any]


class ApprovalLoginRequest(BaseModel):
    password: str


class ApprovalDecisionRequest(BaseModel):
    id: str
    decision: str
    reason: str = ""
    action: str = ""
    actions: list[str] = Field(default_factory=list)


class ApprovalBulkItem(BaseModel):
    id: str
    action: str = ""
    actions: list[str] = Field(default_factory=list)


class ApprovalBulkDecisionRequest(BaseModel):
    ids: list[str] = Field(default_factory=list)
    items: list[ApprovalBulkItem] = Field(default_factory=list)
    decision: str
    reason: str = ""


def log_event(event: str, **fields: Any) -> None:
    record = {"event": event, **fields}
    logger.info(json.dumps(record, default=str))


def _settings():
    return load_settings()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _require_scheduler_oidc(request: Request, audience: str) -> None:
    if os.getenv("CONTROLLER_AUTH_DISABLED", "").lower() in {"1", "true", "yes"}:
        return
    audiences = candidate_audiences(
        os.getenv("CONTROLLER_AUDIENCE"),
        audience,
        request.headers.get("x-forwarded-host") or request.url.hostname,
    )
    try:
        verify_scheduler_oidc(
            request.headers.get("authorization"),
            audiences,
            os.getenv("SCHEDULER_SERVICE_ACCOUNT") or None,
        )
    except Exception as exc:  # noqa: BLE001
        log_event("scheduler_oidc_failed", error=str(exc), audiences=audiences)
        raise HTTPException(status_code=401, detail="Scheduler OIDC authentication failed") from exc


@app.post("/run")
def run_job(body: RunRequest, request: Request) -> dict[str, Any]:
    settings = _settings()
    _require_scheduler_oidc(request, str(request.base_url).rstrip("/"))
    job = body.job
    if job not in JOB_WEBHOOKS:
        raise HTTPException(status_code=400, detail=f"Unknown job {job}")

    execution_id = str(uuid.uuid4())
    lock = ExecutionLock(settings.controller_state_bucket, ttl_seconds=settings.lock_ttl_seconds)
    sql = CloudSQLManager(
        project_id=settings.project_id,
        instance_name=settings.cloud_sql_instance,
        poll_interval_seconds=settings.cloud_sql_poll_interval_seconds,
        start_timeout_seconds=settings.cloud_sql_start_timeout_seconds,
    )
    handle = None
    started_sql = False
    db_started_at = None

    try:
        handle = lock.acquire(job)
        started_at = time.time()
        lock.write_state(
            {
                "execution_id": execution_id,
                "job": job,
                "status": "starting_sql",
                "started_at": started_at,
            }
        )
        log_event("execution_started", execution_id=execution_id, job=job)

        sql.ensure_started()
        started_sql = True
        db_started_at = started_at
        lock.write_state({"execution_id": execution_id, "job": job, "status": "sql_runnable", "started_at": started_at})

        database = Database(settings.sqlalchemy_dsn)
        _wait_for_postgres(database, settings.cloud_sql_start_timeout_seconds)
        database.apply_schema()

        n8n = N8NClient(settings)
        n8n.wait_until_healthy()
        lock.write_state({"execution_id": execution_id, "job": job, "status": "triggering_n8n", "started_at": started_at})

        database.record_execution(
            {
                "execution_id": execution_id,
                "job_name": job,
                "trigger_source": "controller",
                "status": "running",
                "finished_at": None,
                "emails_processed": 0,
                "ai_provider": settings.ai_provider,
                "ai_model": settings.ai_model,
                "error_message": None,
                "details": json.dumps({"dry_run": settings.dry_run}),
            }
        )

        n8n.trigger(job, execution_id)
        result = n8n.wait_for_completion(
            database, execution_id, timeout_seconds=settings.workflow_timeout_seconds
        )
        status = result.get("status", "failed")
        if status == "success" and job in {"intelligence", "subscriptions", "storage"}:
            _sync_approvals(settings, database, job, execution_id)
        log_event("execution_finished", execution_id=execution_id, job=job, status=status)
        return {
            "execution_id": execution_id,
            "job": job,
            "status": status,
            "dry_run": settings.dry_run,
        }
    except LockError as exc:
        log_event("execution_rejected", reason=str(exc), job=job)
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (CloudSQLError, WorkflowError, ConfigurationError) as exc:
        log_event("execution_failed", execution_id=execution_id, job=job, error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        _cleanup(settings, sql, lock, handle, started_sql, db_started_at, execution_id, job)


@app.post("/watchdog")
def watchdog(request: Request) -> dict[str, Any]:
    settings = _settings()
    _require_scheduler_oidc(request, str(request.base_url).rstrip("/"))
    sql = CloudSQLManager(
        project_id=settings.project_id,
        instance_name=settings.cloud_sql_instance,
        poll_interval_seconds=settings.cloud_sql_poll_interval_seconds,
        start_timeout_seconds=settings.cloud_sql_start_timeout_seconds,
    )
    lock = ExecutionLock(settings.controller_state_bucket, ttl_seconds=settings.lock_ttl_seconds)
    state = lock.read_state()
    instance = sql.get_instance()
    current_state = instance.get("state")
    started_at = state.get("started_at")
    lock_held = bool(state.get("status") not in {None, "idle"} and state.get("started_at"))
    if current_state == "RUNNABLE" and not lock_held and not started_at:
        started_at = time.time()
        lock.write_state({**state, "status": state.get("status") or "idle", "started_at": started_at})
        log_event("cloud_sql_watchdog_clock_started", started_at=started_at)
    runtime = time.time() - started_at if started_at else None
    if (
        current_state == "RUNNABLE"
        and runtime
        and runtime > settings.max_db_runtime_seconds
        and not lock_held
    ):
        sql.stop()
        log_event("cloud_sql_left_running", runtime_seconds=runtime, action="stopped_by_watchdog")
        return {"status": "stopped", "runtime_seconds": runtime}

    return {"status": "ok", "cloud_sql_state": current_state, "runtime_seconds": runtime}


@app.post("/v1/ai/classify")
def classify(body: AIRequest, x_webhook_secret: str | None = Header(default=None)) -> dict[str, Any]:
    return _ai_call("classify_email", body.payload, x_webhook_secret)


@app.post("/v1/ai/summarize")
def summarize(body: AIRequest, x_webhook_secret: str | None = Header(default=None)) -> dict[str, Any]:
    from ai.report_format import render_report_html

    response = _ai_call("summarize_emails", body.payload, x_webhook_secret)
    result = dict(response.get("result") or {})
    result["report_html"] = render_report_html(result, body.payload)
    response["result"] = result
    return response


@app.post("/v1/ai/subscriptions")
def subscriptions(body: AIRequest, x_webhook_secret: str | None = Header(default=None)) -> dict[str, Any]:
    return _ai_call("detect_subscriptions", body.payload, x_webhook_secret)


@app.post("/v1/ai/storage")
def storage(body: AIRequest, x_webhook_secret: str | None = Header(default=None)) -> dict[str, Any]:
    return _ai_call("analyze_storage", body.payload, x_webhook_secret)


@app.get("/approvals", response_class=HTMLResponse)
def approval_screen() -> str:
    return APPROVAL_PAGE


@app.post("/approvals/login")
def approval_login(body: ApprovalLoginRequest) -> JSONResponse:
    settings = _settings()
    expected = settings.approval_screen_secret or ""
    provided = body.password or ""
    if not expected or len(provided) != len(expected) or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid approval password")
    response = JSONResponse({"status": "ok"})
    response.set_cookie(
        "approval_session",
        _approval_session_token(settings.approval_screen_secret),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=12 * 3600,
    )
    return response


def _paginate(items: list[dict[str, Any]], page: int, page_size: int) -> dict[str, Any]:
    allowed_sizes = {10, 20, 30, 50}
    size = page_size if page_size in allowed_sizes else 20
    current_page = max(page, 1)
    total = len(items)
    start = (current_page - 1) * size
    return {
        "items": items[start : start + size],
        "total": total,
        "page": current_page,
        "page_size": size,
        "pages": max((total + size - 1) // size, 1),
    }


@app.get("/v1/approvals/items")
def approval_items(
    request: Request,
    kind: str = "intelligence",
    all: bool = False,
    status: str = "pending",
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    settings = _settings()
    _require_approval_session(request, settings.approval_screen_secret)
    store = _approval_store(settings)
    # Subscription jobs mostly write Review/Keep, so the default tab must show them.
    actionable_only = (not all) and kind != "subscription"
    wanted_status = status if status in {"pending", "decided", "all"} else "pending"
    items = store.list_recommendations(
        kind=kind,
        actionable_only=actionable_only,
        status=None if wanted_status == "all" else wanted_status,
    )
    payload = _paginate(items, page, page_size)
    payload["dry_run"] = True
    payload["status"] = wanted_status
    return payload


@app.post("/v1/approvals/decide")
def approval_decide(body: ApprovalDecisionRequest, request: Request) -> dict[str, Any]:
    settings = _settings()
    _require_approval_session(request, settings.approval_screen_secret)
    store = _approval_store(settings)
    try:
        approval = store.record_decision(body.id, body.decision, body.reason, body.action, body.actions)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Recommendation not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    log_event("approval_recorded", recommendation_id=body.id, decision=body.decision)
    return {"status": "recorded", "approval": approval, "dry_run": True}


@app.post("/v1/approvals/decide-bulk")
def approval_decide_bulk(body: ApprovalBulkDecisionRequest, request: Request) -> dict[str, Any]:
    settings = _settings()
    _require_approval_session(request, settings.approval_screen_secret)
    selected = body.items or [ApprovalBulkItem(id=item_id) for item_id in body.ids]
    if not selected:
        raise HTTPException(status_code=400, detail="Select at least one item")
    store = _approval_store(settings)
    approvals = []
    try:
        for item in selected:
            approvals.append(store.record_decision(item.id, body.decision, body.reason, item.action, item.actions))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Recommendation not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    log_event("approval_bulk_recorded", count=len(approvals), decision=body.decision)
    return {"status": "recorded", "count": len(approvals), "approvals": approvals, "dry_run": True}


@app.post("/v1/approvals/sync")
def approval_sync(x_webhook_secret: str | None = Header(default=None)) -> dict[str, Any]:
    settings = _settings()
    _require_secret(settings.webhook_auth_secret, x_webhook_secret)
    sql = CloudSQLManager(
        project_id=settings.project_id,
        instance_name=settings.cloud_sql_instance,
        poll_interval_seconds=settings.cloud_sql_poll_interval_seconds,
        start_timeout_seconds=settings.cloud_sql_start_timeout_seconds,
    )
    sql.ensure_started()
    database = Database(settings.sqlalchemy_dsn)
    _wait_for_postgres(database, settings.cloud_sql_start_timeout_seconds)
    counts = sync_all_recommendations(database, _approval_store(settings))
    log_event("approval_sync_completed", **counts)
    return {"status": "synced", "counts": counts}


@app.get("/v1/ai/provider")
def provider_info(x_webhook_secret: str | None = Header(default=None)) -> dict[str, Any]:
    settings = _settings()
    _require_secret(settings.webhook_auth_secret, x_webhook_secret)
    provider = create_provider(settings)
    return {
        "provider": provider.name,
        "model": provider.model,
        "fallback_enabled": settings.ai_fallback_enabled,
    }


def _ai_call(method: str, payload: dict[str, Any], secret: str | None) -> dict[str, Any]:
    settings = _settings()
    _require_secret(settings.webhook_auth_secret, secret)
    try:
        provider = create_provider(settings)
        result = getattr(provider, method)(payload)
        return {"provider": provider.name, "model": provider.model, "result": result}
    except ConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        log_event("ai_provider_error", method=method, error=str(exc))
        raise HTTPException(status_code=502, detail="AI provider request failed") from exc


def _require_secret(expected: str, provided: str | None) -> None:
    if not verify_webhook_secret({"x-webhook-secret": provided or ""}, expected):
        raise HTTPException(status_code=401, detail="Invalid webhook secret")


def _approval_store(settings) -> ApprovalStore:
    return ApprovalStore(settings.project_id, settings.mailbox_id, settings.firestore_database)


def _approval_session_token(secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), b"approval-screen", hashlib.sha256).hexdigest()


def _require_approval_session(request: Request, secret: str) -> None:
    token = request.cookies.get("approval_session") or ""
    expected = _approval_session_token(secret) if secret else ""
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Approval login required")


def _sync_approvals(settings, database: Database, job: str, execution_id: str) -> None:
    try:
        count = sync_job_recommendations(database, _approval_store(settings), job, execution_id)
        log_event("approval_sync_completed", execution_id=execution_id, job=job, count=count)
    except Exception as exc:  # noqa: BLE001
        log_event("approval_sync_failed", execution_id=execution_id, job=job, error=str(exc))


def _wait_for_postgres(database: Database, timeout_seconds: int) -> None:
    deadline = time.time() + timeout_seconds
    last_error = "not attempted"
    while time.time() < deadline:
        try:
            if database.ping():
                return
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
        time.sleep(5)
    raise CloudSQLError(f"PostgreSQL did not accept connections: {last_error}")


def _cleanup(
    settings,
    sql: CloudSQLManager,
    lock: ExecutionLock,
    handle,
    started_sql: bool,
    db_started_at: float | None,
    execution_id: str,
    job: str,
) -> None:
    kept_running = False
    try:
        if started_sql and settings.keep_cloud_sql_running:
            kept_running = True
            log_event(
                "cloud_sql_kept_running",
                execution_id=execution_id,
                job=job,
                runtime_seconds=(time.time() - db_started_at) if db_started_at else None,
            )
        elif started_sql:
            sql.stop()
            log_event(
                "cloud_sql_stopped",
                execution_id=execution_id,
                job=job,
                runtime_seconds=(time.time() - db_started_at) if db_started_at else None,
            )
    except Exception as exc:  # noqa: BLE001
        log_event("cloud_sql_left_running", execution_id=execution_id, error=str(exc))
        kept_running = True
    finally:
        if handle is not None:
            try:
                lock.release(handle)
            except Exception as exc:  # noqa: BLE001
                log_event("lock_release_failed", execution_id=execution_id, error=str(exc))
        idle_state = {
            "execution_id": execution_id,
            "job": job,
            "status": "idle",
            "finished_at": time.time(),
        }
        if kept_running:
            previous = {}
            try:
                previous = lock.read_state()
            except Exception:  # noqa: BLE001
                previous = {}
            idle_state["started_at"] = previous.get("started_at") or db_started_at or time.time()
        lock.write_state(idle_state)
