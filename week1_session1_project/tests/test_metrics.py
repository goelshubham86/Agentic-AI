from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from portfolio_analyzer.csv_loader import load_transactions
from portfolio_analyzer.metrics import (
    build_holding_snapshots,
    build_performance_metrics,
    lifetime_investment,
    lifetime_proceeds,
    portfolio_value_history,
    total_sales,
    xirr,
)

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "data" / "sample_transactions.csv"


def test_sample_lifetime_totals():
    trades = load_transactions(SAMPLE_CSV)

    assert lifetime_investment(trades) == pytest.approx(15722.94)
    assert total_sales(trades) == 6
    assert lifetime_proceeds(trades) == pytest.approx(9637.44)


def test_snapshots_and_total_return():
    trades = load_transactions(SAMPLE_CSV)
    prices = {"AAPL": 200.0, "MSFT": 400.0, "TSLA": 250.0}
    snapshots = build_holding_snapshots(trades, prices)
    metrics = build_performance_metrics(trades, snapshots, as_of=date(2026, 12, 20))

    expected_value = 10 * 200.0 + 9 * 400.0 + 4 * 250.0
    assert metrics.current_portfolio_value == pytest.approx(expected_value)
    expected_return = expected_value + 9637.44 - 15722.94
    assert metrics.total_return_dollars == pytest.approx(expected_return)
    assert metrics.total_return_percent == pytest.approx(expected_return / 15722.94)
    assert metrics.xirr is not None


def test_portfolio_value_history_uses_holdings_and_prices():
    trades = load_transactions(SAMPLE_CSV)
    dates = pd.date_range("2024-01-03", "2024-01-05", freq="D")
    prices = pd.DataFrame(
        {
            "AAPL": [185.0, 186.0, 187.0],
            "MSFT": [400.0, 401.0, 402.0],
            "TSLA": [200.0, 201.0, 202.0],
        },
        index=dates,
    )

    history = portfolio_value_history(trades, prices, end=date(2024, 1, 5))

    assert list(history.index) == list(dates)
    assert history.iloc[0] == pytest.approx(10 * 185.0)
    assert history.iloc[-1] == pytest.approx(10 * 187.0)


def test_xirr_simple_one_year_double():
    # 2025-01-01 to 2026-01-01 is 365 days, so doubling is a 100% annual return.
    rate = xirr([(date(2025, 1, 1), -100.0), (date(2026, 1, 1), 200.0)])
    assert rate == pytest.approx(1.0, rel=1e-3)
