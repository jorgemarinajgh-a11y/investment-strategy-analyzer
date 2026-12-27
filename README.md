# Investment Strategy Analyzer

An interactive tool for comparing savings and investment scenarios, exploring historical portfolio performance, and understanding financial risk. The project combines personal finance simulation with a reproducible market data workflow.

## What it does

- Compares long-term savings and investment scenarios using editable annual returns, fees, inflation and monthly contributions.
- Shows projected balance, purchasing power, net gains, fee drag and time to a nominal savings target.

- Collects adjusted closing prices with Yahoo Finance or uses deterministic synthetic demo data.
- Validates, aligns and persists price histories in SQLite, with a record of each ingestion.
- Calculates total return, CAGR, annualized volatility, maximum drawdown, Sharpe ratio, beta and correlations.
- Compares asset performance with a configurable benchmark.
- Backtests long-only portfolios using custom target weights and buy-and-hold or monthly rebalancing.
- Compares recurring historical investments with identical deposits kept in cash.
- Generates reproducible historical-return bootstrap scenarios (not forecasts).
- Presents the results in an interactive Streamlit dashboard with CSV exports.

## Savings & Investment

Open **Savings and Investment** in the Streamlit sidebar. Set your initial capital, monthly contribution and investment horizon, then add or edit up to eight scenarios. Compare idle cash, savings and hypothetical investment returns using identical cash flows.

The default rates are illustrative assumptions, not live rates, recommendations or forecasts. Currency labels do not convert currencies. The comparison can be exported as a summary or a complete monthly CSV.

## Historical Contributions

Open **Historical Contributions** in the sidebar to compare up to eight assets with the same initial capital and monthly deposits. Select custom start and end dates within the loaded price history to explore specific market periods. The cash baseline earns no interest, while a separate savings baseline compounds at a configurable assumed annual interest rate using the same deposits. The savings rate is illustrative, not a historical bank rate. An optional additional annual account fee shows how costs affect ending balances. The dashboard shows account value, actual contributions, net gains or losses, and fee impact, with CSV export. Set an assumed annual inflation rate to compare nominal balances with purchasing power in starting-date dollars, in both the chart and the CSV.

The initial deposit is invested at the first common close. Monthly deposits use the last observed common close before the next month; the final observed month is excluded. Fractional shares are assumed. The additional annual fee is applied to existing holdings using elapsed calendar days (365-day year), before new contributions. Fee impact compares the ending balance with the same backtest without this fee. Purchasing power uses constant assumed inflation and actual elapsed calendar days (365-day year), not historical CPI. Contributions and gains remain nominal. Transaction costs, taxes, and currency conversion are not modeled. Synthetic mode is for demonstration; Yahoo Finance mode uses historical adjusted closes.

## Example output

![Synthetic historical and scenario analysis](docs/demo-results.png)

The chart is generated from the reproducible demo dataset and is not a screenshot of the dashboard.

## Quick start

Python 3.11 or 3.12 recommended.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app defaults to **synthetic demo data**, which requires no price-data connection. The ticker symbols are illustrative; the generated values are not real company prices. Switch to Yahoo Finance for actual historical data (requires network access).

You can also run the command-line interface:

```bash
python -m src.main --source demo --period 1y --tickers AAPL MSFT GOOGL --benchmark SPY
python -m unittest discover -s tests -v
```

## Architecture

```text
Yahoo Finance / reproducible synthetic data
                 |
       collect + validate + align
                 |
        SQLite price observations
                 |
        metrics | portfolio backtest | bootstrap
                 |
             CLI / Streamlit
```

| Module | Responsibility |
|---|---|
| `src/data_collection.py` | Historical data ingestion, validation and SQLite storage |
| `src/analysis.py` | Returns, risk measures, alignment and benchmark comparisons |
| `src/simulation.py` | Historical investment simulation, portfolio rebalancing and bootstrap |
| `src/main.py` | Command-line interface |
| `src/projections.py` | Monthly savings and investment scenario comparison |
| `pages/1_Savings_and_Investment.py` | Interactive savings simulator and CSV export |
| `pages/2_Historical_Contributions.py` | Recurring historical investments and cash comparison |
| `app.py` | Interactive historical dashboard and CSV export |
| `tests/` | Deterministic unit tests |

## Methodology and limitations

Long-term projections assume constant effective annual returns and fees, converted to monthly factors. Contributions arrive at month-end, after growth and fees. Purchasing power discounts the projected balance using a constant annual inflation assumption. Fee impact compares the final balance against an otherwise identical zero-fee scenario. Targets are nominal and evaluated at month-end (including the starting balance). Taxes, transaction costs and changing returns are excluded.

Prices use adjusted closes in live mode; calculations use common observed dates, with no silent forward-fill. Daily risk is annualized with 252 trading days. CAGR uses actual elapsed calendar time. Sharpe uses daily excess returns with a configurable constant annual risk-free rate. The portfolio dashboard assumes fractional shares, no fees, taxes, slippage, contributions or withdrawals. The Historical Contributions page models recurring deposits separately. Monthly rebalancing uses month-end close data for subsequent returns.

Bootstrap scenarios resample daily portfolio returns independently, so they ignore dependence, market regimes and other risks. Historical performance and simulated scenarios do not establish future returns. This project is for education and research, not personalized investment advice or automated trading.

## Development roadmap

- Add scheduled incremental ingestion with monitoring and data-quality checks.
- Add transaction costs, rolling backtests and benchmark-relative statistics.
- Add a grounded natural-language report based only on computed metrics, with provenance and validation.
- Deploy a public demo and add screenshots after deployment.

## License

MIT — see LICENSE.
