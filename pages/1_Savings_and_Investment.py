import pandas as pd
import streamlit as st

from src.projections import Scenario, compare_scenarios

st.set_page_config(page_title="Savings & Investment", page_icon="📊", layout="wide")
st.title("Savings & Investment")
st.caption("Compare how the same starting capital and monthly contributions evolve under different assumptions.")

with st.sidebar:
    st.header("Your savings plan")
    currency = st.selectbox("Currency label", ["USD ($)", "EUR (€)", "GBP (£)"])
    symbol = currency.split("(")[1][0]
    initial = st.number_input("Starting capital", min_value=0, max_value=100000000, value=10000, step=100)
    monthly = st.number_input("Monthly contribution", min_value=0, max_value=1000000, value=200, step=25)
    years = st.slider("Time horizon (years)", 1, 50, 20)
    inflation = st.number_input("Annual inflation (%)", -10.0, 50.0, 2.0, step=0.25)
    use_target = st.checkbox("Include a savings target", value=True)
    target = st.number_input("Savings target", min_value=1, max_value=1000000000,
                             value=100000, step=1000) if use_target else None
    st.caption("Monthly contributions are made at the end of each month.")

st.subheader("Compare scenarios")
st.caption("Example rates are editable assumptions, not current product rates or forecasts. No currency conversion is performed.")
defaults = pd.DataFrame({
    "Scenario": ["Cash (0% interest)", "Interest-bearing savings", "Investment scenario"],
    "Annual return (%)": [0.0, 3.0, 6.0],
    "Annual fee (%)": [0.0, 0.0, 0.25],
})
edited = st.data_editor(
    defaults, hide_index=True, num_rows="dynamic", use_container_width=True,
    column_config={
        "Scenario": st.column_config.TextColumn(required=True, max_chars=60),
        "Annual return (%)": st.column_config.NumberColumn(min_value=-99.0, max_value=100.0,
                                                          step=0.25, format="%.2f", required=True),
        "Annual fee (%)": st.column_config.NumberColumn(min_value=0.0, max_value=25.0,
                                                       step=0.05, format="%.2f", required=True),
    },
    key="scenario_editor",
)

try:
    if edited.empty or len(edited) > 8 or edited.isna().any().any():
        raise ValueError("Enter between one and eight complete scenarios.")
    scenarios = [Scenario(str(name).strip(), rate / 100, fee / 100)
                 for name, rate, fee in edited.itertuples(index=False, name=None)]
    histories, summary = compare_scenarios(initial, monthly, years * 12, scenarios,
                                           inflation / 100, target)
except (ValueError, TypeError) as exc:
    st.error(str(exc))
    st.stop()

st.subheader("At the end of your savings plan")
st.caption(f"{years} years · {symbol}{initial + monthly * years * 12:,.0f} total contributed")
display = summary.copy()
for col in display.columns:
    if col != "Months to target":
        display[col] = display[col].map(lambda v: f"{symbol}{v:,.2f}")
if use_target:
    display["Months to target"] = display["Months to target"].map(
        lambda n: "Not reached" if pd.isna(n) else f"{int(n) // 12}y {int(n) % 12}m")
else:
    display = display.drop(columns="Months to target")
st.dataframe(display, use_container_width=True)

nominal, real, contributions = st.tabs(["Projected balance", "Purchasing power", "Contributions and growth"])
with nominal:
    chart = pd.DataFrame({name: frame["Balance"] for name, frame in histories.items()})
    chart.index = chart.index / 12
    chart.index.name = "Years"
    st.line_chart(chart)
    st.caption(f"Nominal balances ({symbol}); assumes a constant annual return for each scenario.")
with real:
    chart = pd.DataFrame({name: frame["Real value"] for name, frame in histories.items()})
    chart.index = chart.index / 12
    chart.index.name = "Years"
    st.line_chart(chart)
    st.caption(f"Values in today's {currency}, discounted by the assumed inflation rate.")
with contributions:
    selected = st.selectbox("Scenario", list(histories))
    frame = histories[selected]
    chart = frame[["Contributed", "Balance"]].copy()
    chart.index = chart.index / 12
    chart.index.name = "Years"
    st.line_chart(chart)
    st.caption("Balance minus contributions is the net gain or loss after ongoing fees.")

st.download_button("Download scenario comparison", summary.to_csv(),
                   "scenario_comparison.csv", "text/csv")
monthly_data = pd.concat(histories, names=["Scenario"])
st.download_button("Download monthly projections", monthly_data.to_csv(),
                   "monthly_projections.csv", "text/csv")

with st.expander("How it works"):
    st.markdown("""
    - Annual returns and fees are converted to equivalent monthly factors.
    - The existing balance grows first, then the monthly fee is deducted and the contribution is added.
    - Purchasing power discounts the projected balance by the chosen inflation rate.
    - Fees paid are the accumulated direct charges. Fee impact also includes forgone compounding.
    - Target dates use nominal balances and the first month at which the target is reached.
    - These are hypothetical constant-rate scenarios, not forecasts. Taxes, transaction costs,
      changing returns and product-specific terms are not modeled.
    """)
