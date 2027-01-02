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


def contribution_returns(balances, contributed):
    if not balances.index.equals(contributed.index):
        raise ValueError("Balances and contributions must share dates.")
    if not np.isfinite(balances.to_numpy()).all() or not np.isfinite(contributed.to_numpy()).all():
        raise ValueError("Balances and contributions must be finite.")
    previous = balances.shift()
    deposits = contributed.diff()
    return balances.sub(deposits, axis=0).div(previous.where(previous > 0)) - 1


def contribution_metrics(balances, contributed):
    returns = contribution_returns(balances, contributed)
    results = {}
    for name in balances:
        daily = returns[name].dropna()
        if daily.empty:
            results[name] = [np.nan, np.nan, np.nan]
            continue
        growth = (1 + daily).cumprod()
        peak = growth.cummax().clip(lower=1)
        results[name] = [
            (growth.iloc[-1] - 1) * 100,
            daily.std() * np.sqrt(TRADING_DAYS) * 100,
            (growth / peak - 1).min() * 100,
        ]
    return pd.DataFrame.from_dict(results, orient="index", columns=[
        "Time-weighted return (%)", "Annual volatility (%)", "Max drawdown (%)"
    ])


def rolling_contribution_returns(balances, contributed, window):
    if not isinstance(window, int) or isinstance(window, bool) or window < 1:
        raise ValueError("The rolling window must be a positive number of observations.")
    factors = 1 + contribution_returns(balances, contributed)
    growth = factors.rolling(window, min_periods=window).apply(np.prod, raw=True)
    return (growth - 1) * 100


def rolling_contribution_volatility(balances, contributed, window):
    if not isinstance(window, int) or isinstance(window, bool) or window < 2:
        raise ValueError("The volatility window must contain at least two observations.")
    returns = contribution_returns(balances, contributed)
    return returns.rolling(window, min_periods=window).std() * np.sqrt(TRADING_DAYS) * 100


def rolling_contribution_drawdown(balances, contributed, window):
    if not isinstance(window, int) or isinstance(window, bool) or window < 1:
        raise ValueError("The rolling window must be a positive number of observations.")

    def max_drawdown(period_returns):
        wealth = np.concatenate(([1.0], np.cumprod(1 + period_returns)))
        peak = np.maximum.accumulate(wealth)
        return (wealth / peak - 1).min() * 100

    returns = contribution_returns(balances, contributed)
    return returns.rolling(window, min_periods=window).apply(max_drawdown, raw=True)
