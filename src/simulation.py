"""Historical portfolio backtests and reproducible block-free bootstrap scenarios."""
import numpy as np
import pandas as pd


def simulator(money, data):
    gain = (data["Close"].iloc[-1] / data["Close"].iloc[0] - 1) * money
    return money + gain, gain


def simulate_all(stocks, money, data, spy_return):
    results = {}
    for stock in stocks:
        value, gain = simulator(money, data[stock])
        percent_return = (data[stock]["Close"].iloc[-1] / data[stock]["Close"].iloc[0] - 1) * 100
        results[stock] = (value, gain, percent_return > spy_return)
    return results


def portfolio_value(prices, weights, initial=10000, rebalance="buy_and_hold"):
    """Long-only fully invested, frictionless hypothetical backtest.
    Rebalance at month-end close, applying target weights to subsequent returns.
    """
    w = pd.Series(weights, dtype=float).reindex(prices.columns)
    if w.isna().any() or (w < 0).any() or not np.isclose(w.sum(), 1) or initial <= 0:
        raise ValueError("Weights must be nonnegative and total 100%; initial value must be positive.")
    if rebalance not in {"buy_and_hold", "monthly"}:
        raise ValueError("Unsupported rebalance frequency.")
    holdings = initial * w / prices.iloc[0]
    values = []
    for i, (date, row) in enumerate(prices.iterrows()):
        value = float((holdings * row).sum())
        values.append(value)
        if rebalance == "monthly" and i + 1 < len(prices) and date.month != prices.index[i+1].month:
            holdings = value * w / row
    return pd.Series(values, index=prices.index, name="Portfolio")


def bootstrap_scenarios(values, horizon=252, paths=1000, seed=42):
    """IID daily-return bootstrap; illustrative scenarios, not a forecast."""
    if horizon <= 0 or paths <= 0:
        raise ValueError("Positive horizon and path count required.")
    returns = values.pct_change().dropna().to_numpy()
    if len(returns) < 2 or not np.isfinite(returns).all() or (returns <= -1).any():
        raise ValueError("Insufficient valid historical returns.")
    samples = np.random.default_rng(seed).choice(returns, size=(paths, horizon), replace=True)
    simulated = values.iloc[-1] * np.cumprod(1 + samples, axis=1)
    paths_with_start = np.column_stack([np.full(paths, values.iloc[-1]), simulated])
    return pd.DataFrame(np.percentile(paths_with_start, [5, 50, 95], axis=0).T,
                        columns=["5th percentile", "Median", "95th percentile"])


def recurring_backtest(prices, initial, monthly, annual_fee=0.0):
    """Compare fractional-share investments with the same cash contributions."""
    if not all(np.isfinite(amount) and amount >= 0 for amount in (initial, monthly)):
        raise ValueError("Initial and monthly contributions must be finite and nonnegative.")
    if not np.isfinite(annual_fee) or not 0 <= annual_fee < 1:
        raise ValueError("Annual fee must be at least 0 and less than 1.")
    if initial == 0 and monthly == 0:
        raise ValueError("Enter an initial or monthly contribution.")
    if not isinstance(prices.index, pd.DatetimeIndex) or prices.index.hasnans:
        raise ValueError("Prices require dated observations.")
    if (len(prices) < 2 or prices.empty or not prices.index.is_unique
            or not prices.index.is_monotonic_increasing or not prices.columns.is_unique):
        raise ValueError("Prices must contain at least two unique, sorted dates and unique assets.")
    if not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError("Prices must be finite and positive.")

    months = prices.index.to_period("M")
    if (np.diff(months.asi8) > 1).any():
        raise ValueError("The price history is missing one or more complete months.")
    deposits = pd.Series(0.0, index=prices.index, name="Monthly deposits")
    completed_months = np.r_[months[:-1] != months[1:], False]
    deposits.iloc[completed_months] = monthly
    cash_flows = deposits.copy()
    cash_flows.iloc[0] += initial
    contributions = cash_flows.cumsum().rename("Total contributed")
    purchases = prices.rdiv(cash_flows, axis=0)
    if annual_fee == 0:
        shares = purchases.cumsum()
    else:
        holdings = purchases.to_numpy(copy=True)
        elapsed_days = np.diff(prices.index) / np.timedelta64(1, "D")
        for i, days in enumerate(elapsed_days, start=1):
            holdings[i] += holdings[i - 1] * (1 - annual_fee) ** (days / 365)
        shares = pd.DataFrame(holdings, index=prices.index, columns=prices.columns)
    balances = shares * prices
    return balances, contributions, deposits


def select_price_window(prices, start, end):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if pd.isna(start) or pd.isna(end) or start > end:
        raise ValueError("Choose a valid start and end date.")
    if prices.empty or not isinstance(prices.index, pd.DatetimeIndex):
        raise ValueError("No dated prices available.")
    if start < prices.index.min() or end > prices.index.max():
        raise ValueError("Select dates within the available price history.")
    selected = prices.loc[(prices.index >= start) & (prices.index <= end)]
    if len(selected) < 2:
        raise ValueError("Select a period with at least two trading days.")
    return selected


def inflation_adjusted_values(balances, annual_inflation):
    if not np.isfinite(annual_inflation) or annual_inflation <= -1:
        raise ValueError("Annual inflation must be greater than -100%.")
    if balances.empty or not isinstance(balances.index, pd.DatetimeIndex):
        raise ValueError("Balances require dated observations.")
    if balances.index.hasnans or not balances.index.is_monotonic_increasing:
        raise ValueError("Balance dates must be valid and sorted.")
    elapsed_years = (balances.index - balances.index[0]).total_seconds() / (365 * 86400)
    factors = (1 + annual_inflation) ** elapsed_years
    return balances.div(factors, axis=0)


def savings_balance(contributions, annual_interest=0.0):
    if not np.isfinite(annual_interest) or annual_interest <= -1:
        raise ValueError("Annual interest must be greater than -100%.")
    if (contributions.empty or not isinstance(contributions.index, pd.DatetimeIndex)
            or contributions.index.hasnans or not contributions.index.is_monotonic_increasing
            or not contributions.index.is_unique):
        raise ValueError("Contributions require unique, sorted dates.")
    if not np.isfinite(contributions.to_numpy()).all() or (contributions < 0).any():
        raise ValueError("Contributions must be finite and nonnegative.")
    deposits = contributions.diff().fillna(contributions.iloc[0])
    if (deposits < 0).any():
        raise ValueError("Cumulative contributions must not decrease.")
    balances = deposits.to_numpy(dtype=float, copy=True)
    elapsed_days = np.diff(contributions.index) / np.timedelta64(1, "D")
    for i, days in enumerate(elapsed_days, start=1):
        balances[i] += balances[i - 1] * (1 + annual_interest) ** (days / 365)
    return pd.Series(balances, index=contributions.index, name="Savings (with interest)")
