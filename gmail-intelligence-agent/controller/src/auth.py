"""Request authentication helpers."""

from __future__ import annotations

import hmac
from typing import Mapping

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token


def verify_webhook_secret(headers: Mapping[str, str], expected: str) -> bool:
    provided = headers.get("x-webhook-secret") or headers.get("X-Webhook-Secret") or ""
    if not expected:
        return False
    return hmac.compare_digest(provided, expected)


def verify_oidc_token(authorization_header: str | None, audience: str) -> dict:
    if not authorization_header or not authorization_header.lower().startswith("bearer "):
        raise PermissionError("Missing bearer token")
    token = authorization_header.split(" ", 1)[1]
    return id_token.verify_oauth2_token(token, google_requests.Request(), audience=audience)


def candidate_audiences(*values: str | None) -> list[str]:
    audiences: list[str] = []
    for raw in values:
        if not raw:
            continue
        value = raw.strip().rstrip("/")
        if not value:
            continue
        variants = {value}
        if value.startswith("https://"):
            variants.add("http://" + value[len("https://") :])
        elif value.startswith("http://"):
            variants.add("https://" + value[len("http://") :])
        elif "://" not in value:
            variants.add("https://" + value)
            variants.add("http://" + value)
        for item in variants:
            if item not in audiences:
                audiences.append(item)
    return audiences


def verify_scheduler_oidc(
    authorization_header: str | None,
    audiences: list[str],
    expected_email: str | None = None,
) -> dict:
    last_error: Exception | None = None
    for audience in audiences:
        try:
            claims = verify_oidc_token(authorization_header, audience)
            email = str(claims.get("email") or "")
            if expected_email and email != expected_email:
                raise PermissionError("OIDC token email does not match the scheduler service account")
            return claims
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    if last_error is None:
        raise PermissionError("No OIDC audience configured")
    raise last_error
