"""Financial metrics calculated from positive, aligned adjusted closing prices."""
import numpy as np
import pandas as pd

TRADING_DAYS = 252


def calculate_return(data):
    close = data["Close"]
    return float((close.iloc[-1] / close.iloc[0] - 1) * 100)


def calculate_volatility(data):
    """Annualized sample volatility in percentage points."""
    return float(data["Close"].pct_change().dropna().std() * np.sqrt(TRADING_DAYS) * 100)


def drawdown_series(prices):
    return prices / prices.cummax() - 1


def drawdown(data):
    return float(drawdown_series(data["Close"]).min() * 100)


def normalize_prices(prices):
    return prices.div(prices.iloc[0]) * 100


def align_prices(series):
    """Inner join on dates; never forward-fill missing prices."""
    prices = pd.concat(series, axis=1, join="inner").sort_index().dropna()
    if len(prices) < 3 or not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError("At least three common dates with finite, positive prices are required.")
    return prices


def metrics(prices, benchmark, risk_free_rate=0.0):
    """Rates use decimals internally. Reported %-columns use percentage points."""
    daily = prices.pct_change().dropna()
    bench_daily = benchmark.pct_change().dropna()
    years = (prices.index[-1] - prices.index[0]).days / 365.25
    total = prices.iloc[-1] / prices.iloc[0] - 1
    vol = daily.std()
    daily_rf = (1 + risk_free_rate) ** (1 / TRADING_DAYS) - 1
    sharpe = (daily.mean() - daily_rf) / vol * np.sqrt(TRADING_DAYS) if vol > 0 else np.nan
    beta = daily.cov(bench_daily) / bench_daily.var() if bench_daily.var() > 0 else np.nan
    return {
        "Total return (%)": total * 100,
        "CAGR (%)": ((1 + total) ** (1 / years) - 1) * 100 if years > 0 else np.nan,
        "Annual volatility (%)": vol * np.sqrt(TRADING_DAYS) * 100,
        "Max drawdown (%)": drawdown_series(prices).min() * 100,
        "Sharpe ratio": sharpe,
        "Beta": beta,
    }


def metrics_table(prices, benchmark, risk_free_rate=0.0):
    return pd.DataFrame({name: metrics(prices[name], prices[benchmark], risk_free_rate)
                         for name in prices}).T


def relative_performance(prices, benchmark):
    normalized = normalize_prices(prices)
    return normalized.div(normalized[benchmark], axis=0) * 100
