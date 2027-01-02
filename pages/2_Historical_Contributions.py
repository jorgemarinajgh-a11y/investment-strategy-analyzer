import re
import pandas as pd
import streamlit as st

from src.analysis import align_prices, contribution_metrics, rolling_contribution_returns, rolling_contribution_volatility, rolling_contribution_drawdown
from src.data_collection import collect
from src.simulation import inflation_adjusted_values, recurring_backtest, savings_balance, select_price_window

st.set_page_config(page_title="Historical Contributions", layout="wide")
st.title("Historical Contributions")
st.caption("Explore what would have happened if you had invested the same amount regularly in different assets instead of keeping it in cash.")

with st.sidebar:
    source_label = st.radio("Price data", ["Synthetic demo", "Yahoo Finance"])
    source = "demo" if source_label == "Synthetic demo" else "live"
    tickers = st.text_input("Assets (comma-separated)", "SPY, AAPL, MSFT")
    period = st.selectbox("History", ["6mo", "1y", "2y", "5y"], index=3)
    initial = st.number_input("Initial capital ($)", min_value=0, value=1000, step=100)
    monthly = st.number_input("Monthly contribution ($)", min_value=0, value=200, step=25)
    annual_fee = st.number_input("Additional annual fee (%)", min_value=0.0, max_value=25.0, value=0.0, step=0.1)
    inflation = st.number_input("Assumed annual inflation (%)", min_value=-10.0, max_value=25.0, value=0.0, step=0.5)
    savings_rate = st.number_input("Assumed annual savings interest (%)", min_value=0.0, max_value=25.0, value=2.0, step=0.5)
    run = st.button("Run backtest", type="primary")

if run or "contribution_prices" not in st.session_state:
    symbols = list(dict.fromkeys(t.strip().upper() for t in tickers.split(",") if t.strip()))
    if not 1 <= len(symbols) <= 8 or not all(re.fullmatch(r"[A-Z0-9.^=-]{1,15}", t) for t in symbols):
        st.error("Enter one to eight valid tickers.")
        st.stop()
    try:
        prices = align_prices(collect(symbols, period, source))
        if initial == 0 and monthly == 0:
            raise ValueError("Enter an initial or monthly contribution.")
        st.session_state.contribution_prices = (prices, source, initial, monthly)
    except (ValueError, TypeError) as exc:
        st.error(str(exc))
        st.stop()

prices, source, initial, monthly = st.session_state.contribution_prices
first, last = prices.index[0].date(), prices.index[-1].date()
st.subheader("Backtest dates")
st.caption("Choose any period within the loaded history. Results use the first and last available trading dates in this range.")
left, right = st.columns(2)
start = left.date_input("Start date", first, min_value=first, max_value=last,
                        key=f"history_start_{first}_{last}")
end = right.date_input("End date", last, min_value=first, max_value=last,
                       key=f"history_end_{first}_{last}")
try:
    selected = select_price_window(prices, start, end)
    gross, contributed, deposits = recurring_backtest(selected, initial, monthly)
    balances = recurring_backtest(selected, initial, monthly, annual_fee / 100)[0] if annual_fee else gross
except (ValueError, TypeError) as exc:
    st.error(str(exc))
    st.stop()

if source == "demo":
    st.warning("SYNTHETIC DEMO — prices are simulated and do not represent actual market history.")
else:
    st.info("Historical adjusted closing prices from Yahoo Finance. Compare assets quoted in the same currency; no currency conversion is performed.")

st.caption(f"{balances.index[0].date()} to {balances.index[-1].date()} · "
           f"${initial:,.0f} initially · ${monthly:,.0f} monthly · {annual_fee:g}% annual fee")
savings = savings_balance(contributed, savings_rate / 100)
baselines = {"Cash (no interest)": contributed, savings.name: savings}
comparison = balances.assign(**baselines)
real_comparison = inflation_adjusted_values(comparison, inflation / 100)
st.metric("Total contributed", f"${contributed.iloc[-1]:,.2f}")
st.subheader("Account value over time")
value_basis = st.radio("Value basis", ["Nominal dollars", "Starting-date dollars"], horizontal=True)
st.line_chart(real_comparison if value_basis == "Starting-date dollars" else comparison)
st.subheader("Results")
ending = comparison.iloc[-1]
gross_ending = gross.assign(**baselines).iloc[-1]
summary = pd.DataFrame({
    "Ending balance ($)": ending,
    "Ending purchasing power ($)": real_comparison.iloc[-1],
    "Total contributed ($)": contributed.iloc[-1],
    "Net gain / loss ($)": ending - contributed.iloc[-1],
    "Ending balance without fee ($)": gross_ending,
    "Fee impact ($)": gross_ending - ending,
})
st.dataframe(summary.round(2), width="stretch")
st.caption(f"Purchasing power uses {inflation:g}% assumed annual inflation and is expressed in starting-date dollars. Other results are nominal.")
st.caption("Fee impact is the difference in ending value, including lost growth, not just fees paid.")
st.subheader("Return and risk")
st.dataframe(contribution_metrics(comparison, contributed).round(2), width="stretch")
st.caption("Metrics remove month-end deposits before calculating returns. Risk is measured on nominal, fee-adjusted returns. Volatility uses 252 observations per year; unavailable metrics are blank.")
st.subheader("Rolling returns")
window = st.selectbox("Rolling window (observations)", [21, 63, 126, 252])
rolling = rolling_contribution_returns(comparison, contributed, window).dropna(how="all")
if rolling.empty:
    st.info("Select a longer funded history or a shorter rolling window.")
else:
    st.line_chart(rolling)
st.caption("Each point shows the compounded return (%) over the previous selected number of observed intervals, after removing deposits. Windows are not calendar months or years.")
st.subheader("Rolling annualized volatility")
rolling_volatility = rolling_contribution_volatility(comparison, contributed, window).dropna(how="all")
if rolling_volatility.empty:
    st.info("Select a longer funded history or a shorter rolling window.")
else:
    st.line_chart(rolling_volatility)
st.caption("Annualized sample volatility (%) of deposit-adjusted returns over the same rolling window, using 252 observations per year.")
st.subheader("Rolling maximum drawdown")
rolling_drawdown = rolling_contribution_drawdown(comparison, contributed, window).dropna(how="all")
if rolling_drawdown.empty:
    st.info("Select a longer funded history or a shorter rolling window.")
else:
    st.line_chart(rolling_drawdown)
st.caption("Worst peak-to-trough loss (%) within each rolling window, based on deposit-adjusted returns. Each window starts at a wealth index of 1.")
st.subheader("Growth after contributions")
st.line_chart(comparison.sub(contributed, axis=0))
st.download_button("Download historical comparison",
                   comparison.join(real_comparison.add_prefix("Real: ")).assign(**{"Total contributed": contributed, "Monthly deposits": deposits}).to_csv(),
                   "historical_contributions.csv", "text/csv")

with st.expander("Backtest assumptions"):
    st.markdown("""
    The initial contribution buys fractional shares at the first common closing price.
    Monthly contributions buy more shares at the last common observed close before the next calendar month.
    The final observed month is excluded from monthly deposits because it may be incomplete.
    Each asset and the two cash alternatives receive identical deposits. Cash earns no interest.
    Savings earns the assumed effective annual interest rate, compounded by elapsed calendar days
    (365-day year), before each new deposit. The rate is illustrative, not a historical bank rate.
    Adjusted prices approximate reinvested distributions. The optional fee is an additional hypothetical account fee,
    applied to existing holdings using elapsed calendar days and a 365-day year before each new deposit.
    Cash and savings have no additional account fee. Taxes, transaction costs, slippage and foreign exchange are excluded.
    Purchasing power uses a constant assumed annual inflation rate, not actual historical CPI.
    Time-weighted return compounds period returns after removing deposits. Drawdown uses the resulting wealth index.
    Volatility is annualized with 252 daily observations; metrics start once a positive balance is invested.
    Historical returns are not forecasts.
    """)
