"""Market-data ingestion, validation, reproducible demo and SQLite snapshots."""
import hashlib
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

PERIODS = {"6mo": 126, "1y": 252, "2y": 504, "5y": 1260}
DEMO_END = "2026-08-28"


def clean_close(history):
    if "Close" not in history or history.empty:
        raise ValueError("No closing prices returned.")
    close = pd.to_numeric(history["Close"], errors="coerce")
    close.index = pd.DatetimeIndex(close.index).tz_localize(None).normalize()
    close = close[~close.index.duplicated(keep="last")].sort_index().dropna()
    if len(close) < 3 or not np.isfinite(close.to_numpy()).all() or (close <= 0).any():
        raise ValueError("Invalid or insufficient closing-price observations.")
    return close.astype(float)


def demo_close(ticker, period):
    # Synthetic prices deliberately use a fixed end date and stable per-symbol seed.
    dates = pd.bdate_range(end=DEMO_END, periods=PERIODS["5y"] + 1)
    seed = int.from_bytes(hashlib.sha256(ticker.encode()).digest()[:4], "big")
    market = np.random.default_rng(42).normal(0.00025, 0.009, len(dates))
    rng = np.random.default_rng(seed)
    log_returns = market + rng.normal(0.0001, 0.004 if ticker == "SPY" else 0.012, len(dates))
    close = pd.Series(100 * np.exp(np.cumsum(log_returns)), index=dates, name="Close")
    return close.iloc[-(PERIODS[period] + 1):]


def get_data(ticker_symbol, period="1y"):
    import yfinance as yf
    return yf.Ticker(ticker_symbol).history(period=period, auto_adjust=True)


def collect(tickers, period, source="demo"):
    if period not in PERIODS or source not in {"demo", "live"}:
        raise ValueError("Unsupported period or source.")
    results = {}
    for ticker in dict.fromkeys(tickers):
        try:
            results[ticker] = demo_close(ticker, period) if source == "demo" else clean_close(get_data(ticker, period))
        except Exception as exc:
            raise ValueError(f"{ticker}: unable to obtain valid price history ({exc})") from exc
    return results


def save_snapshot(prices, source, period, db_path="data/prices.sqlite3"):
    """Upsert time series; segregate synthetic data from downloaded prices."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    records = [(source, ticker, date.date().isoformat(), float(value))
               for ticker in prices for date, value in prices[ticker].items()]
    with sqlite3.connect(path) as connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS prices (
          source TEXT NOT NULL, ticker TEXT NOT NULL, date TEXT NOT NULL,
          close REAL NOT NULL, PRIMARY KEY (source, ticker, date))""")
        connection.executemany("""INSERT INTO prices VALUES (?, ?, ?, ?)
          ON CONFLICT(source,ticker,date) DO UPDATE SET close=excluded.close""", records)
        connection.execute("""CREATE TABLE IF NOT EXISTS ingestion_log (
          id INTEGER PRIMARY KEY, source TEXT, period TEXT, rows INTEGER,
          ingested_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        connection.execute("INSERT INTO ingestion_log(source, period, rows) VALUES (?,?,?)",
                           (source, period, len(records)))
    return len(records)
