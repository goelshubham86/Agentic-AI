"""Common AI provider interface used by workflows through the controller gateway."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class AIProvider(ABC):
    name: str
    model: str

    @abstractmethod
    def classify_email(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def summarize_emails(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def detect_subscriptions(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def analyze_storage(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
