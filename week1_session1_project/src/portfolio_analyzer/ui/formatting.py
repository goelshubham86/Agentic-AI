"""Display helpers for Streamlit tables and metrics."""

from __future__ import annotations

import pandas as pd

from portfolio_analyzer.models import HoldingSnapshot


def format_currency(value: float) -> str:
    return f"${value:,.2f}"


def format_percent(value: float) -> str:
    return f"{value * 100:,.2f}%"


def trades_display_frame(trades: pd.DataFrame) -> pd.DataFrame:
    display = trades.loc[
        :, ["date", "ticker", "transaction_type", "quantity", "price"]
    ].copy()
    display["date"] = pd.to_datetime(display["date"]).dt.strftime("%Y-%m-%d")
    display["amount"] = (trades["quantity"] * trades["price"]).round(2)
    display["price"] = display["price"].round(2)
    return display.rename(
        columns={
            "date": "Date",
            "ticker": "Ticker",
            "transaction_type": "Type",
            "quantity": "Quantity",
            "price": "Price",
            "amount": "Amount",
        }
    )


def holdings_display_frame(snapshots: list[HoldingSnapshot]) -> pd.DataFrame:
    rows = [
        {
            "Ticker": snapshot.ticker,
            "Current quantity": snapshot.quantity,
            "Average cost basis": round(snapshot.average_cost, 2),
            "Current price": round(snapshot.current_price, 2),
            "Market value": round(snapshot.market_value, 2),
            "Profit/gain ($)": round(snapshot.profit_dollars, 2),
            "Profit/gain (%)": snapshot.profit_percent,
        }
        for snapshot in snapshots
    ]
    return pd.DataFrame(rows)
