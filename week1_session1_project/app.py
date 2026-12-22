"""Streamlit entry point for the portfolio analyzer."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from portfolio_analyzer.config import PRICE_CACHE_TTL_SECONDS
from portfolio_analyzer.metrics import (
    build_holding_snapshots,
    build_performance_metrics,
    portfolio_value_history,
)
from portfolio_analyzer.prices import PriceFetchError, get_current_prices, get_price_history
from portfolio_analyzer.ui.allocation_tab import render_allocation_tab
from portfolio_analyzer.ui.performance_tab import render_performance_tab
from portfolio_analyzer.ui.upload_tab import render_upload_tab

PROJECT_ROOT = Path(__file__).resolve().parent


st.set_page_config(
    page_title="Portfolio Analyzer",
    page_icon="📈",
    layout="wide",
)


@st.cache_data(ttl=PRICE_CACHE_TTL_SECONDS, show_spinner=False)
def cached_current_prices(tickers: tuple[str, ...]) -> dict[str, float]:
    return get_current_prices(list(tickers))


@st.cache_data(ttl=PRICE_CACHE_TTL_SECONDS, show_spinner=False)
def cached_price_history(
    tickers: tuple[str, ...],
    start: str,
    end: str,
) -> pd.DataFrame:
    return get_price_history(
        list(tickers),
        start=date.fromisoformat(start),
        end=date.fromisoformat(end),
    )


def main() -> None:
    st.title("Stock Market Portfolio Analyzer")
    st.caption("Upload trades, review allocation, and track lifetime performance.")

    upload_tab, allocation_tab, performance_tab = st.tabs(
        ["Transactions", "Allocation", "Performance"]
    )

    with upload_tab:
        trades = render_upload_tab(PROJECT_ROOT)

    if trades is not None:
        _ensure_market_data(trades)

    with allocation_tab:
        render_allocation_tab()

    with performance_tab:
        render_performance_tab()


def _ensure_market_data(trades: pd.DataFrame) -> None:
    if (
        st.session_state.get("snapshots") is not None
        and st.session_state.get("metrics") is not None
        and st.session_state.get("value_history") is not None
    ):
        return

    tickers = tuple(sorted(trades["ticker"].unique()))
    start = pd.to_datetime(trades["date"]).min().date()
    end = date.today()
    st.session_state.price_error = None

    try:
        with st.spinner("Fetching market prices from Yahoo Finance..."):
            current_prices = cached_current_prices(tickers)
            history = cached_price_history(tickers, start.isoformat(), end.isoformat())
            snapshots = build_holding_snapshots(trades, current_prices)
            metrics = build_performance_metrics(trades, snapshots, as_of=end)
            value_history = portfolio_value_history(trades, history, end=end)
    except (PriceFetchError, KeyError) as exc:
        st.session_state.price_error = str(exc)
        return

    st.session_state.snapshots = snapshots
    st.session_state.metrics = metrics
    st.session_state.value_history = value_history
    st.session_state.price_error = None


if __name__ == "__main__":
    main()
