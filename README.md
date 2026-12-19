# Investment Strategy Analyzer

An interactive financial analytics project combining data engineering, portfolio research and statistical simulation. It extends an earlier Python stock comparison script into a reproducible research workflow.

## What it does

- Collects adjusted closing prices with Yahoo Finance or uses deterministic synthetic demo data.
- Validates, aligns and persists price histories in SQLite, with a record of each ingestion.
- Calculates total return, CAGR, annualized volatility, maximum drawdown, Sharpe ratio, beta and correlations.
- Compares asset performance with a configurable benchmark.
- Backtests long-only portfolios using custom target weights and buy-and-hold or monthly rebalancing.
- Generates reproducible historical-return bootstrap scenarios (not forecasts).
- Presents the results in an interactive Streamlit dashboard with CSV exports.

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
| `app.py` | Interactive dashboard and CSV export |
| `tests/` | Deterministic unit tests |

## Methodology and limitations

Prices use adjusted closes in live mode; calculations use common observed dates, with no silent forward-fill. Daily risk is annualized with 252 trading days. CAGR uses actual elapsed calendar time. Sharpe uses daily excess returns with a configurable constant annual risk-free rate. Backtests assume fractional shares, no fees, taxes or slippage, and no contributions or withdrawals. Monthly rebalancing uses month-end close data for subsequent returns.

Bootstrap scenarios resample daily portfolio returns independently, so they ignore dependence, market regimes and other risks. Historical performance and simulated scenarios do not establish future returns. This project is for education and research, not personalized investment advice or automated trading.

## Development roadmap

- Add scheduled incremental ingestion with monitoring and data-quality checks.
- Add transaction costs, rolling backtests and benchmark-relative statistics.
- Add a grounded natural-language report based only on computed metrics, with provenance and validation.
- Deploy a public demo and add screenshots after deployment.

## License

MIT — see LICENSE.
