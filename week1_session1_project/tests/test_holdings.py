from pathlib import Path

from portfolio_analyzer.csv_loader import load_transactions
from portfolio_analyzer.holdings import current_holdings, holdings_as_of

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "data" / "sample_transactions.csv"


def test_sample_current_holdings():
    trades = load_transactions(SAMPLE_CSV)
    holdings = {holding.ticker: holding for holding in current_holdings(trades)}

    assert set(holdings) == {"AAPL", "MSFT", "TSLA"}
    assert holdings["AAPL"].quantity == 10
    assert holdings["MSFT"].quantity == 9
    assert holdings["TSLA"].quantity == 4

    assert holdings["AAPL"].average_cost == pytest_approx(182.39)
    assert holdings["MSFT"].average_cost == pytest_approx(415.495)
    assert holdings["TSLA"].average_cost == pytest_approx(196.865)


def test_holdings_as_of_first_trade():
    trades = load_transactions(SAMPLE_CSV)
    holdings = holdings_as_of(trades, trades["date"].min().date())
    assert len(holdings) == 1
    assert holdings[0].ticker == "AAPL"
    assert holdings[0].quantity == 10


def pytest_approx(value: float):
    import pytest

    return pytest.approx(value, rel=1e-9, abs=1e-9)
