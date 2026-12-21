import re
import pandas as pd
import streamlit as st

from src.analysis import align_prices
from src.data_collection import collect
from src.simulation import recurring_backtest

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
    run = st.button("Run backtest", type="primary")

if run or "contribution_backtest" not in st.session_state:
    symbols = list(dict.fromkeys(t.strip().upper() for t in tickers.split(",") if t.strip()))
    if not 1 <= len(symbols) <= 8 or not all(re.fullmatch(r"[A-Z0-9.^=-]{1,15}", t) for t in symbols):
        st.error("Enter one to eight valid tickers.")
        st.stop()
    try:
        prices = align_prices(collect(symbols, period, source))
        balances, contributed, deposits = recurring_backtest(prices, initial, monthly)
        st.session_state.contribution_backtest = (balances, contributed, deposits, source, initial, monthly)
    except (ValueError, TypeError) as exc:
        st.error(str(exc))
        st.stop()

balances, contributed, deposits, source, initial, monthly = st.session_state.contribution_backtest
if source == "demo":
    st.warning("SYNTHETIC DEMO — prices are simulated and do not represent actual market history.")
else:
    st.info("Historical adjusted closing prices from Yahoo Finance. Compare assets quoted in the same currency; no currency conversion is performed.")

st.caption(f"{balances.index[0].date()} to {balances.index[-1].date()} · "
           f"${initial:,.0f} initially · ${monthly:,.0f} monthly")
comparison = balances.assign(**{"Cash (no interest)": contributed})
st.metric("Total contributed", f"${contributed.iloc[-1]:,.2f}")
st.subheader("Account value over time")
st.line_chart(comparison)
st.subheader("Results")
ending = comparison.iloc[-1]
summary = pd.DataFrame({
    "Ending balance ($)": ending,
    "Total contributed ($)": contributed.iloc[-1],
    "Net gain / loss ($)": ending - contributed.iloc[-1],
})
st.dataframe(summary.round(2), use_container_width=True)
st.subheader("Growth after contributions")
st.line_chart(balances.sub(contributed, axis=0))
st.download_button("Download historical comparison",
                   comparison.assign(**{"Total contributed": contributed, "Monthly deposits": deposits}).to_csv(),
                   "historical_contributions.csv", "text/csv")

with st.expander("Backtest assumptions"):
    st.markdown("""
    The initial contribution buys fractional shares at the first common closing price.
    Monthly contributions buy more shares at the last common observed close before the next calendar month.
    The final observed month is excluded from monthly deposits because it may be incomplete.
    Each asset receives identical deposits; cash earns no interest.
    Adjusted prices approximate reinvested distributions. Fees, taxes, slippage and foreign exchange are excluded.
    Historical returns are not forecasts.
    """)
