"""Typed records used across the analyzer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Trade:
    ticker: str
    date: date
    transaction_type: str
    quantity: float
    price: float

    @property
    def amount(self) -> float:
        return self.quantity * self.price


@dataclass(frozen=True)
class Holding:
    ticker: str
    quantity: float
    average_cost: float
    cost_basis: float


@dataclass(frozen=True)
class HoldingSnapshot:
    ticker: str
    quantity: float
    average_cost: float
    current_price: float
    market_value: float
    profit_dollars: float
    profit_percent: float


@dataclass(frozen=True)
class PerformanceMetrics:
    lifetime_investment: float
    total_sales: int
    lifetime_proceeds: float
    current_portfolio_value: float
    total_return_dollars: float
    total_return_percent: float
    xirr: float | None
