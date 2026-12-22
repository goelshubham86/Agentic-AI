"""Tab 3: lifetime performance metrics and value trend."""

from __future__ import annotations

import streamlit as st

from portfolio_analyzer.charts import portfolio_value_line
from portfolio_analyzer.models import PerformanceMetrics
from portfolio_analyzer.ui.formatting import format_currency, format_percent


def render_performance_tab() -> None:
    st.subheader("Historical performance")

    if st.session_state.get("trades") is None:
        st.info("Load transactions on the first tab to see performance metrics.")
        return
    if st.session_state.get("price_error"):
        st.error(st.session_state.price_error)
        return

    metrics: PerformanceMetrics | None = st.session_state.get("metrics")
    history = st.session_state.get("value_history")
    if metrics is None or history is None:
        st.warning("Performance metrics are not available yet.")
        return

    row1 = st.columns(3)
    row1[0].metric("Total lifetime investment", format_currency(metrics.lifetime_investment))
    row1[1].metric("Total sales", f"{metrics.total_sales}")
    row1[2].metric("Lifetime proceeds", format_currency(metrics.lifetime_proceeds))

    row2 = st.columns(3)
    row2[0].metric("Current portfolio value", format_currency(metrics.current_portfolio_value))
    row2[1].metric(
        "Total return",
        format_currency(metrics.total_return_dollars),
        delta=format_percent(metrics.total_return_percent),
    )
    row2[2].metric(
        "XIRR",
        format_percent(metrics.xirr) if metrics.xirr is not None else "N/A",
    )

    st.plotly_chart(portfolio_value_line(history), width="stretch")
