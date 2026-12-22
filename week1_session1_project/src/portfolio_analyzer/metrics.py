"""Portfolio performance metrics and value history."""

from __future__ import annotations

from datetime import date

import pandas as pd

from portfolio_analyzer.config import BUY, SELL
from portfolio_analyzer.holdings import current_holdings, quantity_history
from portfolio_analyzer.models import HoldingSnapshot, PerformanceMetrics


def build_holding_snapshots(
    trades: pd.DataFrame,
    current_prices: dict[str, float],
) -> list[HoldingSnapshot]:
    snapshots: list[HoldingSnapshot] = []
    for holding in current_holdings(trades):
        if holding.ticker not in current_prices:
            raise KeyError(f"Missing current price for {holding.ticker}")
        current_price = float(current_prices[holding.ticker])
        market_value = holding.quantity * current_price
        profit_dollars = market_value - holding.cost_basis
        profit_percent = (
            profit_dollars / holding.cost_basis if holding.cost_basis else 0.0
        )
        snapshots.append(
            HoldingSnapshot(
                ticker=holding.ticker,
                quantity=holding.quantity,
                average_cost=holding.average_cost,
                current_price=current_price,
                market_value=market_value,
                profit_dollars=profit_dollars,
                profit_percent=profit_percent,
            )
        )
    return snapshots


def lifetime_investment(trades: pd.DataFrame) -> float:
    buys = trades.loc[trades["transaction_type"] == BUY]
    return float((buys["quantity"] * buys["price"]).sum())


def total_sales(trades: pd.DataFrame) -> int:
    return int((trades["transaction_type"] == SELL).sum())


def lifetime_proceeds(trades: pd.DataFrame) -> float:
    sells = trades.loc[trades["transaction_type"] == SELL]
    return float((sells["quantity"] * sells["price"]).sum())


def current_portfolio_value(snapshots: list[HoldingSnapshot]) -> float:
    return float(sum(snapshot.market_value for snapshot in snapshots))


def total_return(
    portfolio_value: float,
    proceeds: float,
    investment: float,
) -> tuple[float, float]:
    dollars = portfolio_value + proceeds - investment
    percent = dollars / investment if investment else 0.0
    return dollars, percent


def portfolio_value_history(
    trades: pd.DataFrame,
    price_history: pd.DataFrame,
    end: date | None = None,
) -> pd.Series:
    """Return daily portfolio market value from the first trade through end."""
    start = pd.Timestamp(trades["date"].min()).normalize()
    last = pd.Timestamp(end or date.today()).normalize()
    dates = pd.date_range(start=start, end=last, freq="D")

    prices = price_history.copy()
    prices.index = pd.to_datetime(prices.index).tz_localize(None).normalize()
    prices = prices.reindex(dates).ffill().bfill()

    quantities = quantity_history(trades, dates)
    tickers = [ticker for ticker in quantities.columns if ticker in prices.columns]
    missing = [ticker for ticker in quantities.columns if ticker not in prices.columns]
    if missing:
        raise KeyError("Missing price history for: " + ", ".join(missing))

    values = quantities[tickers].mul(prices[tickers]).sum(axis=1)
    values.name = "portfolio_value"
    return values


def cash_flows(
    trades: pd.DataFrame,
    portfolio_value: float,
    as_of: date | None = None,
) -> list[tuple[date, float]]:
    flows: list[tuple[date, float]] = []
    for row in trades.itertuples(index=False):
        amount = float(row.quantity) * float(row.price)
        signed = -amount if row.transaction_type == BUY else amount
        flows.append((pd.Timestamp(row.date).date(), signed))
    flows.append((as_of or date.today(), float(portfolio_value)))
    flows.sort(key=lambda item: item[0])
    return flows


def xirr(cash_flow_items: list[tuple[date, float]]) -> float | None:
    """Solve annualized XIRR. Returns None if it cannot be computed."""
    if len(cash_flow_items) < 2:
        return None
    amounts = [amount for _, amount in cash_flow_items]
    if not any(amount > 0 for amount in amounts) or not any(amount < 0 for amount in amounts):
        return None

    start = cash_flow_items[0][0]

    def npv(rate: float) -> float:
        total = 0.0
        for cash_date, amount in cash_flow_items:
            years = (cash_date - start).days / 365.0
            total += amount / ((1.0 + rate) ** years)
        return total

    low = -0.9999
    high = 10.0
    npv_low = npv(low)
    npv_high = npv(high)
    if npv_low * npv_high > 0:
        return None

    for _ in range(100):
        mid = (low + high) / 2.0
        npv_mid = npv(mid)
        if abs(npv_mid) < 1e-7:
            return mid
        if npv_low * npv_mid <= 0:
            high = mid
            npv_high = npv_mid
        else:
            low = mid
            npv_low = npv_mid
    return (low + high) / 2.0


def build_performance_metrics(
    trades: pd.DataFrame,
    snapshots: list[HoldingSnapshot],
    as_of: date | None = None,
) -> PerformanceMetrics:
    investment = lifetime_investment(trades)
    proceeds = lifetime_proceeds(trades)
    value = current_portfolio_value(snapshots)
    return_dollars, return_percent = total_return(value, proceeds, investment)
    rate = xirr(cash_flows(trades, value, as_of=as_of))
    return PerformanceMetrics(
        lifetime_investment=investment,
        total_sales=total_sales(trades),
        lifetime_proceeds=proceeds,
        current_portfolio_value=value,
        total_return_dollars=return_dollars,
        total_return_percent=return_percent,
        xirr=rate,
    )
