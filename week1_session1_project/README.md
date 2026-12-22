# Stock Market Portfolio Analyzer

A Streamlit app that turns a CSV of historical trades into allocation, holdings, and lifetime performance views. Current and historical prices come from Yahoo Finance via `yfinance`.

## CSV format

```csv
ticker,date,transaction_type,quantity,price
AAPL,2024-01-03,BUY,10,185.07
AAPL,2024-07-03,SELL,7,215.8
```

- `ticker`: stock symbol
- `date`: `YYYY-MM-DD`
- `transaction_type`: `BUY` or `SELL`
- `quantity`: positive share count
- `price`: trade price per share

A sample file is included at `data/sample_transactions.csv`.

## Setup

This project uses [UV](https://docs.astral.sh/uv/). From the repository root:

```bash
cd week1_session1_project
uv sync
```

## Run

```bash
uv run streamlit run app.py
```

Then open the local URL Streamlit prints, usually `http://localhost:8501`.

## Tabs

1. **Transactions** — upload a CSV or load the sample file, then review the trades.
2. **Allocation** — pie chart of current market value, plus a holdings table with quantity, average cost basis, current price, and profit/gain.
3. **Performance** — lifetime investment, sell count, proceeds, current value, total return, XIRR, and a portfolio-value trend line.

## Metric definitions

- **Average cost basis**: remaining cost of a ticker divided by shares still held. Sells reduce quantity and cost basis; they do not change the average cost of leftover shares.
- **Total lifetime investment**: sum of `quantity × price` for every buy.
- **Total sales**: number of sell transactions.
- **Lifetime proceeds**: sum of `quantity × price` for every sell.
- **Current portfolio value**: current holdings marked to the latest Yahoo Finance close. Sale cash is treated as withdrawn.
- **Total return**: `current value + lifetime proceeds − lifetime investment`, shown in dollars and as a percent of lifetime investment.
- **XIRR**: annualized return from dated cash flows. Buys are outflows, sells are inflows, and today's portfolio value is a final inflow.

## Tests

```bash
cd week1_session1_project
uv run pytest
```

## Assumptions

- USD prices
- No commissions, taxes, dividends, or cash balance
- Average-cost accounting
- Fully closed tickers drop off the holdings table and pie chart
