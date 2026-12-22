from pathlib import Path

import pandas as pd
import pytest

from portfolio_analyzer.csv_loader import CsvValidationError, load_transactions
from portfolio_analyzer.holdings import HoldingsError, validate_positions

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "data" / "sample_transactions.csv"


def test_load_sample_transactions():
    trades = load_transactions(SAMPLE_CSV)

    assert list(trades.columns[:5]) == [
        "ticker",
        "date",
        "transaction_type",
        "quantity",
        "price",
    ]
    assert len(trades) == 13
    assert set(trades["ticker"]) == {"AAPL", "MSFT", "TSLA"}
    assert trades["date"].is_monotonic_increasing


def test_missing_columns_raise():
    csv = "ticker,date,quantity,price\nAAPL,2024-01-03,10,185.07\n"
    with pytest.raises(CsvValidationError, match="missing required columns"):
        load_transactions(csv.encode())


def test_invalid_transaction_type_raises():
    csv = (
        "ticker,date,transaction_type,quantity,price\n"
        "AAPL,2024-01-03,HOLD,10,185.07\n"
    )
    with pytest.raises(CsvValidationError, match="BUY or SELL"):
        load_transactions(csv.encode())


def test_oversell_raises():
    csv = (
        "ticker,date,transaction_type,quantity,price\n"
        "AAPL,2024-01-03,BUY,10,185.07\n"
        "AAPL,2024-07-03,SELL,11,215.80\n"
    )
    trades = load_transactions(csv.encode())
    with pytest.raises(HoldingsError, match="exceeds shares owned"):
        validate_positions(trades)


def test_column_names_are_normalized():
    csv = (
        " Ticker , Date , Transaction_Type , Quantity , Price \n"
        "aapl,2024-01-03,buy,10,185.07\n"
    )
    trades = load_transactions(csv.encode())
    assert trades.loc[0, "ticker"] == "AAPL"
    assert trades.loc[0, "transaction_type"] == "BUY"
    assert isinstance(trades.loc[0, "date"], pd.Timestamp)
