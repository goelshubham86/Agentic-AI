"""Shared constants for the portfolio analyzer."""

REQUIRED_COLUMNS = ("ticker", "date", "transaction_type", "quantity", "price")
BUY = "BUY"
SELL = "SELL"
ALLOWED_TRANSACTION_TYPES = (BUY, SELL)
DATE_FORMAT = "%Y-%m-%d"
PRICE_CACHE_TTL_SECONDS = 15 * 60
SAMPLE_CSV_RELATIVE_PATH = "data/sample_transactions.csv"
