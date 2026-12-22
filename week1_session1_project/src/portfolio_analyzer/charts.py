"""Plotly charts for allocation and performance."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from portfolio_analyzer.models import HoldingSnapshot


def allocation_pie(snapshots: list[HoldingSnapshot]) -> go.Figure:
    frame = pd.DataFrame(
        {
            "ticker": [snapshot.ticker for snapshot in snapshots],
            "market_value": [snapshot.market_value for snapshot in snapshots],
        }
    )
    figure = px.pie(
        frame,
        names="ticker",
        values="market_value",
        hole=0.35,
        title="Portfolio allocation by market value",
    )
    figure.update_traces(textposition="inside", textinfo="percent+label")
    figure.update_layout(margin=dict(t=60, b=20, l=20, r=20), legend_title_text="Ticker")
    return figure


def portfolio_value_line(history: pd.Series) -> go.Figure:
    frame = history.rename("portfolio_value").reset_index()
    frame.columns = ["date", "portfolio_value"]
    figure = px.line(
        frame,
        x="date",
        y="portfolio_value",
        title="Portfolio value over time",
    )
    figure.update_layout(
        xaxis_title="Date",
        yaxis_title="Portfolio value ($)",
        margin=dict(t=60, b=20, l=20, r=20),
        hovermode="x unified",
    )
    figure.update_yaxes(tickprefix="$", separatethousands=True)
    return figure
