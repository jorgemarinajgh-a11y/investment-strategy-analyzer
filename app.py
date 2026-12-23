"""Interactive analytical dashboard. Run: streamlit run app.py."""
import re
import pandas as pd
import streamlit as st

from src.analysis import align_prices, metrics, metrics_table, normalize_prices, drawdown_series, relative_performance
from src.data_collection import collect, save_snapshot
from src.simulation import portfolio_value, bootstrap_scenarios

st.set_page_config(page_title="Investment Strategy Analyzer", page_icon="📈", layout="wide")
st.title("Investment Strategy Analyzer")
st.caption("Portfolio research · Historical performance · Risk analysis")

with st.sidebar:
    st.header("Analysis settings")
    source_label = st.radio("Price data", ["Synthetic demo", "Yahoo Finance"])
    source = "demo" if source_label == "Synthetic demo" else "live"
    tickers = st.text_input("Portfolio tickers (comma-separated)", "AAPL, MSFT, GOOGL")
    benchmark = st.text_input("Benchmark", "SPY").strip().upper()
    period = st.selectbox("History", ["6mo", "1y", "2y", "5y"], index=1)
    amount = st.number_input("Initial capital ($)", min_value=100, value=10000, step=100)
    rebalance_label = st.selectbox("Rebalancing", ["Buy and hold", "Monthly"])
    rf = st.number_input("Annual risk-free rate (%)", min_value=0.0, max_value=20.0, value=0.0, step=0.25)
    symbols = list(dict.fromkeys(t.strip().upper() for t in tickers.split(",") if t.strip()))
    st.subheader("Target weights")
    weights = {}
    if 1 <= len(symbols) <= 10:
        for ticker in symbols:
            weights[ticker] = st.number_input(f"{ticker} allocation (%)", 0.0, 100.0,
                                              100.0 / len(symbols), step=0.5, key=f"w_{ticker}")
        st.caption(f"Total allocation: {sum(weights.values()):.1f}%")
    run = st.button("Run analysis", type="primary", use_container_width=True)
    st.caption("Research tool. No trades, recommendations, or price forecasts.")

if run or "result" not in st.session_state:
    if not 1 <= len(symbols) <= 10 or not benchmark or not all(
        re.fullmatch(r"[A-Z0-9.^=-]{1,15}", t) for t in symbols + [benchmark]
    ):
        st.error("Enter 1–10 valid portfolio tickers and a valid benchmark.")
        st.stop()
    if abs(sum(weights.values()) - 100) > 0.05:
        st.error("Allocation must total 100%.")
        st.stop()
    try:
        with st.spinner("Collecting and aligning price data…"):
            prices = align_prices(collect(symbols + [benchmark], period, source))
            rows = save_snapshot(prices, source, period)
            normalized_weights = {t: v / sum(weights.values()) for t, v in weights.items()}
            values = portfolio_value(prices[symbols], normalized_weights, amount,
                                     "monthly" if rebalance_label == "Monthly" else "buy_and_hold")
            st.session_state.result = (prices, values, benchmark, source, period, amount,
                                       rf / 100, rows, rebalance_label, normalized_weights)
    except Exception as exc:
        st.error(f"Analysis unavailable: {exc}")
        st.stop()

prices, values, benchmark, source, period, amount, rf, rows, rebalance_label, weights = st.session_state.result
if source == "demo":
    st.warning("SYNTHETIC DEMO — ticker labels are illustrative; all prices and results are simulated.")
else:
    st.info("Historical adjusted closing prices from Yahoo Finance; availability is provider-dependent.")
st.caption(f"{prices.index[0].date()} — {prices.index[-1].date()} · {len(prices)} common observations · "
           f"{rebalance_label} · {rows:,} price records stored during analysis")
bench_values = prices[benchmark] / prices[benchmark].iloc[0] * amount
portfolio_metrics = metrics(values, bench_values, rf)
bench_metrics = metrics(bench_values, bench_values, rf)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending portfolio value", f"${values.iloc[-1]:,.2f}")
c2.metric("Total return", f"{portfolio_metrics['Total return (%)']:.2f}%",
          f"{portfolio_metrics['Total return (%)'] - bench_metrics['Total return (%)']:+.2f} pp vs {benchmark}")
c3.metric("Annualized volatility", f"{portfolio_metrics['Annual volatility (%)']:.2f}%")
c4.metric("Maximum drawdown", f"{portfolio_metrics['Max drawdown (%)']:.2f}%")

overview, assets, scenarios, methodology = st.tabs(["Portfolio", "Asset analytics", "Scenario lab", "Methodology"])
with overview:
    st.subheader("Historical value")
    st.line_chart(pd.concat([values, bench_values.rename(f"{benchmark} benchmark")], axis=1))
    st.subheader("Drawdown from prior peak (%)")
    st.area_chart(drawdown_series(values) * 100, color="#e76f51")
    st.subheader("Portfolio versus benchmark")
    summary = pd.DataFrame([portfolio_metrics, bench_metrics], index=["Portfolio", benchmark])
    st.dataframe(summary.round(2), use_container_width=True)
    st.write("Target allocation")
    st.bar_chart(pd.Series(weights, name="Allocation").mul(100))
    st.download_button("Download portfolio and benchmark history", pd.concat([values, bench_values.rename(benchmark)], axis=1).to_csv(),
                       file_name="portfolio_history.csv", mime="text/csv")
with assets:
    st.subheader("Indexed performance (start = 100)")
    st.line_chart(normalize_prices(prices))
    st.subheader(f"Relative performance versus {benchmark} (start = 100)")
    st.line_chart(relative_performance(prices, benchmark))
    st.subheader("Asset risk and return")
    table = metrics_table(prices, benchmark, rf)
    st.dataframe(table.round(2), use_container_width=True)
    st.download_button("Download asset metrics", table.to_csv(), "asset_metrics.csv", "text/csv")
    st.subheader("Daily return correlations")
    st.dataframe(prices.pct_change().dropna().corr().round(2), use_container_width=True)
with scenarios:
    st.subheader("Historical return bootstrap")
    st.caption("Resamples observed portfolio daily returns independently; does not predict actual market prices.")
    horizon = st.slider("Trading-day horizon", 21, 252, 126, step=21)
    bands = bootstrap_scenarios(values, horizon=horizon, paths=1000, seed=42)
    st.line_chart(bands)
    st.dataframe(bands.tail(1).round(2), use_container_width=True)
    st.caption("1,000 scenarios; 5th/50th/95th percentiles are pointwise across paths, not confidence guarantees.")
with methodology:
    st.markdown("""
    **Price data:** adjusted closing prices or explicitly synthetic demo data. Only dates shared by all assets are used.

    **Risk:** daily sample standard deviation × √252. Sharpe uses daily excess returns and annualizes their ratio.
    Beta is covariance of daily asset and benchmark returns divided by benchmark variance.
    CAGR is annualized using elapsed calendar days; max drawdown is the largest peak-to-trough loss.

    **Backtest:** long-only target weights, initial investment made at the first closing price. Monthly rebalancing
    occurs at the last available close before the next month. Transaction costs, taxes, slippage and cash flows
    are excluded. Results are hypothetical and may suffer from asset-selection bias.

    **Scenarios:** independent historical return resampling assumes that the observed return distribution is
    representative; volatility clustering, changing regimes and extreme events can invalidate that assumption.

    **Storage:** validated aligned price observations are saved in SQLite, keyed by source, ticker and date.
    Demo and live observations remain separate.
    """)
