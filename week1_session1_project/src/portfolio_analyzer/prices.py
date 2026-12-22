"""Fetch current and historical prices from Yahoo Finance."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import yfinance as yf


class PriceFetchError(RuntimeError):
    """Raised when market prices cannot be loaded."""


def get_price_history(
    tickers: list[str],
    start: date,
    end: date,
) -> pd.DataFrame:
    """Return daily closes indexed by date, with one column per ticker."""
    if not tickers:
        raise PriceFetchError("No tickers to price.")

    unique_tickers = sorted({ticker.upper() for ticker in tickers})
    raw = yf.download(
        tickers=unique_tickers,
        start=start.isoformat(),
        end=(end + timedelta(days=1)).isoformat(),
        auto_adjust=True,
        progress=False,
        threads=True,
    )
    closes = _extract_closes(raw, unique_tickers)
    if closes.empty:
        raise PriceFetchError("Yahoo Finance returned no price history.")

    missing = [ticker for ticker in unique_tickers if ticker not in closes.columns]
    if missing:
        raise PriceFetchError(
            "Yahoo Finance did not return prices for: " + ", ".join(missing)
        )

    closes = closes.reindex(columns=unique_tickers)
    closes.index = pd.to_datetime(closes.index).tz_localize(None).normalize()
    closes = closes.sort_index()
    closes = closes.ffill().bfill()

    still_missing = [ticker for ticker in unique_tickers if closes[ticker].isna().all()]
    if still_missing:
        raise PriceFetchError(
            "Yahoo Finance did not return usable prices for: " + ", ".join(still_missing)
        )
    return closes


def get_current_prices(tickers: list[str], as_of: date | None = None) -> dict[str, float]:
    """Return the latest available close for each ticker."""
    end = as_of or date.today()
    start = end - timedelta(days=14)
    history = get_price_history(tickers, start=start, end=end)
    latest = history.ffill().iloc[-1]
    return {ticker: float(latest[ticker]) for ticker in history.columns}


def _extract_closes(raw: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    if raw is None or raw.empty:
        return pd.DataFrame()

    if isinstance(raw.columns, pd.MultiIndex):
        level0 = set(map(str, raw.columns.get_level_values(0)))
        level1 = set(map(str, raw.columns.get_level_values(1)))
        if "Close" in level0:
            closes = raw["Close"].copy()
        elif "Close" in level1:
            closes = raw.xs("Close", axis=1, level=1).copy()
        else:
            raise PriceFetchError("Yahoo Finance response did not include Close prices.")
    else:
        if "Close" not in raw.columns:
            raise PriceFetchError("Yahoo Finance response did not include Close prices.")
        closes = raw[["Close"]].copy()
        closes.columns = [tickers[0]]

    if isinstance(closes, pd.Series):
        closes = closes.to_frame(name=tickers[0])

    closes.columns = [str(column).upper() for column in closes.columns]
    return closes
