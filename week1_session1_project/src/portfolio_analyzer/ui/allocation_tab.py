"""Tab 2: allocation pie chart and current holdings table."""

from __future__ import annotations

import streamlit as st

from portfolio_analyzer.charts import allocation_pie
from portfolio_analyzer.models import HoldingSnapshot
from portfolio_analyzer.ui.formatting import holdings_display_frame


def render_allocation_tab() -> None:
    st.subheader("Portfolio allocation")

    if st.session_state.get("trades") is None:
        st.info("Load transactions on the first tab to see allocation and holdings.")
        return
    if st.session_state.get("price_error"):
        st.error(st.session_state.price_error)
        return

    snapshots: list[HoldingSnapshot] | None = st.session_state.get("snapshots")
    if not snapshots:
        st.warning("There are no open holdings to display.")
        return

    st.plotly_chart(allocation_pie(snapshots), width="stretch")
    st.subheader("Current holdings")
    st.dataframe(
        holdings_display_frame(snapshots),
        width="stretch",
        hide_index=True,
        column_config={
            "Current quantity": st.column_config.NumberColumn(format="%.4g"),
            "Average cost basis": st.column_config.NumberColumn(format="$%.2f"),
            "Current price": st.column_config.NumberColumn(format="$%.2f"),
            "Market value": st.column_config.NumberColumn(format="$%.2f"),
            "Profit/gain ($)": st.column_config.NumberColumn(format="$%.2f"),
            "Profit/gain (%)": st.column_config.NumberColumn(format="percent"),
        },
    )

    total_value = sum(snapshot.market_value for snapshot in snapshots)
    total_profit = sum(snapshot.profit_dollars for snapshot in snapshots)
    total_cost = sum(snapshot.quantity * snapshot.average_cost for snapshot in snapshots)
    total_percent = total_profit / total_cost if total_cost else 0.0
    cols = st.columns(3)
    cols[0].metric("Total market value", f"${total_value:,.2f}")
    cols[1].metric("Total unrealized P&L", f"${total_profit:,.2f}")
    cols[2].metric("Total unrealized return", f"{total_percent * 100:,.2f}%")
