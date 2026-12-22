"""Replay trades with average-cost accounting."""

from __future__ import annotations

from datetime import date

import pandas as pd

from portfolio_analyzer.config import BUY, SELL
from portfolio_analyzer.models import Holding


class HoldingsError(ValueError):
    """Raised when trades cannot be applied to a portfolio."""


def current_holdings(trades: pd.DataFrame) -> list[Holding]:
    """Return open positions after replaying every trade."""
    positions = _replay(trades)
    holdings = [
        Holding(
            ticker=ticker,
            quantity=position["quantity"],
            average_cost=position["cost_basis"] / position["quantity"],
            cost_basis=position["cost_basis"],
        )
        for ticker, position in sorted(positions.items())
        if position["quantity"] > 0
    ]
    return holdings


def holdings_as_of(trades: pd.DataFrame, as_of: date) -> list[Holding]:
    """Return open positions using trades on or before as_of."""
    subset = trades.loc[trades["date"].dt.date <= as_of]
    if subset.empty:
        return []
    return current_holdings(subset)


def quantity_history(trades: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Return daily share quantities for each ticker."""
    tickers = sorted(trades["ticker"].unique())
    history = pd.DataFrame(0.0, index=dates, columns=tickers)
    positions = {ticker: 0.0 for ticker in tickers}

    trades_by_date = {
        trade_date: group
        for trade_date, group in trades.groupby(trades["date"].dt.normalize())
    }

    for current in dates:
        day_trades = trades_by_date.get(pd.Timestamp(current))
        if day_trades is not None:
            for row in day_trades.itertuples(index=False):
                if row.transaction_type == BUY:
                    positions[row.ticker] += float(row.quantity)
                elif row.transaction_type == SELL:
                    positions[row.ticker] -= float(row.quantity)
                    if positions[row.ticker] < -1e-9:
                        raise HoldingsError(
                            f"Sell of {row.quantity} {row.ticker} on {row.date.date()} "
                            "exceeds shares owned."
                        )
                    if abs(positions[row.ticker]) < 1e-9:
                        positions[row.ticker] = 0.0
        history.loc[current] = [positions[ticker] for ticker in tickers]

    return history


def validate_positions(trades: pd.DataFrame) -> None:
    """Raise if any sell exceeds shares owned on that date."""
    _replay(trades)


def _replay(trades: pd.DataFrame) -> dict[str, dict[str, float]]:
    positions: dict[str, dict[str, float]] = {}

    for row in trades.itertuples(index=False):
        ticker = row.ticker
        quantity = float(row.quantity)
        price = float(row.price)
        position = positions.setdefault(ticker, {"quantity": 0.0, "cost_basis": 0.0})

        if row.transaction_type == BUY:
            position["quantity"] += quantity
            position["cost_basis"] += quantity * price
            continue

        if row.transaction_type != SELL:
            raise HoldingsError(f"Unsupported transaction type: {row.transaction_type}")

        if quantity - position["quantity"] > 1e-9:
            trade_date = pd.Timestamp(row.date).date()
            raise HoldingsError(
                f"Sell of {quantity} {ticker} on {trade_date} exceeds shares owned "
                f"({position['quantity']})."
            )

        average_cost = (
            position["cost_basis"] / position["quantity"] if position["quantity"] else 0.0
        )
        position["quantity"] -= quantity
        position["cost_basis"] -= quantity * average_cost
        if position["quantity"] <= 1e-9:
            position["quantity"] = 0.0
            position["cost_basis"] = 0.0

    return positions
