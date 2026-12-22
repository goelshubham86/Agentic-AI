"""Tab 1: upload and review historical transactions."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from portfolio_analyzer.config import BUY, SAMPLE_CSV_RELATIVE_PATH, SELL
from portfolio_analyzer.csv_loader import CsvValidationError, load_transactions
from portfolio_analyzer.holdings import HoldingsError, validate_positions
from portfolio_analyzer.ui.formatting import trades_display_frame


def render_upload_tab(project_root: Path) -> pd.DataFrame | None:
    st.subheader("Upload historical transactions")
    st.write(
        "Upload a CSV with columns `ticker`, `date`, `transaction_type`, "
        "`quantity`, and `price`. Dates should be `YYYY-MM-DD`, and "
        "`transaction_type` should be `BUY` or `SELL`."
    )

    uploaded = st.file_uploader("Transaction CSV", type=["csv"])
    use_sample = st.button("Use sample data")

    if uploaded is not None:
        _load_into_session(uploaded, source_name=uploaded.name)
    elif use_sample:
        sample_path = project_root / SAMPLE_CSV_RELATIVE_PATH
        _load_into_session(sample_path, source_name=sample_path.name)

    trades = st.session_state.get("trades")
    source_name = st.session_state.get("source_name")
    load_error = st.session_state.get("load_error")

    if load_error:
        st.error(load_error)
        return None
    if trades is None:
        st.info("Upload a CSV or use the sample file to get started.")
        return None

    st.success(f"Loaded {len(trades)} transactions from {source_name}.")
    _render_summary(trades)
    st.dataframe(
        trades_display_frame(trades),
        width="stretch",
        hide_index=True,
        column_config={
            "Price": st.column_config.NumberColumn(format="$%.2f"),
            "Amount": st.column_config.NumberColumn(format="$%.2f"),
        },
    )
    return trades


def _load_into_session(source, source_name: str) -> None:
    try:
        trades = load_transactions(source)
        validate_positions(trades)
    except (CsvValidationError, HoldingsError) as exc:
        st.session_state.trades = None
        st.session_state.source_name = None
        st.session_state.load_error = str(exc)
        _clear_computed_state()
        return

    st.session_state.trades = trades
    st.session_state.source_name = source_name
    st.session_state.load_error = None
    _clear_computed_state()


def _clear_computed_state() -> None:
    for key in ("snapshots", "metrics", "value_history", "price_error"):
        st.session_state.pop(key, None)


def _render_summary(trades: pd.DataFrame) -> None:
    buys = int((trades["transaction_type"] == BUY).sum())
    sells = int((trades["transaction_type"] == SELL).sum())
    tickers = trades["ticker"].nunique()
    start = pd.to_datetime(trades["date"]).min().strftime("%Y-%m-%d")
    end = pd.to_datetime(trades["date"]).max().strftime("%Y-%m-%d")

    cols = st.columns(4)
    cols[0].metric("Trades", len(trades))
    cols[1].metric("Buys", buys)
    cols[2].metric("Sells", sells)
    cols[3].metric("Tickers", tickers)
    st.caption(f"Date range: {start} → {end}")
