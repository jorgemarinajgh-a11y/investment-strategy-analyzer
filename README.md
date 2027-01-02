# Investment Strategy Analyzer

A Python and Streamlit application for exploring how different saving and investing decisions affect wealth over time.

The idea is to make financial scenarios easier to understand: what happens if someone keeps their money in cash, puts it in a savings account, or invests it regularly? How do inflation, fees, market performance, and risk change the outcome?

The project brings together personal finance simulations, historical market data, portfolio analysis, and interactive visualizations in one place.

## What you can do

| Module | What it helps you explore |
| --- | --- |
| [Savings & Investment](pages/1_Savings_and_Investment.py) | Compare hypothetical saving and investing plans over 1–50 years. |
| [Historical Contributions](pages/2_Historical_Contributions.py) | See how regular contributions would have performed in selected historical assets, cash, and savings. |
| [Portfolio Analytics](app.py) | Build and evaluate a portfolio, compare it with a benchmark, and analyze risk. |

## Application overview

### 1. Savings & Investment

Explore long-term financial decisions without needing historical market data.

- Set starting capital, monthly contributions, and a time horizon.
- Compare up to eight scenarios with different annual returns and fees.
- See nominal balances, inflation-adjusted purchasing power, contributions, and net gains.
- Estimate when a nominal savings target would be reached under each set of assumptions.
- Export the comparison and monthly projections to CSV.

**Example:** Compare what would happen to an initial $5,000 and $200 in monthly contributions over 20 years if the money were held in cash, saved at an assumed interest rate, or invested under a hypothetical return scenario.

### 2. Historical Contributions

Use historical market prices to explore the effect of investing consistently, rather than trying to predict future returns.

- Choose up to eight assets, a historical date range, initial capital, and monthly contributions.
- Compare each asset with idle cash and an interest-bearing savings account using identical deposits.
- Adjust an additional annual investment fee and an assumed annual savings interest rate.
- Compare nominal account values with inflation-adjusted purchasing power.
- View investment gains or losses, the impact of fees, and account growth over time.
- Compare time-weighted return, annualized volatility, and maximum drawdown without treating deposits as investment returns.
- Explore rolling returns, annualized volatility, and maximum drawdown over 21, 63, 126 or 252 observed intervals to compare how performance and risk change through time.
- Export the nominal and inflation-adjusted balance histories and contributions to CSV.

**Example:** Use the same initial deposit and monthly contributions to compare SPY, AAPL, savings, and cash over a selected historical period. Change the fee and inflation assumptions to see how much they affect the results.

### 3. Portfolio Analytics

Analyze historical returns and risk for a portfolio of up to ten assets.

- Set custom asset weights and compare buy-and-hold with monthly rebalancing.
- Select a benchmark and compare portfolio performance against it.
- Explore indexed returns, drawdowns, relative performance, and asset correlations.
- Calculate total return, CAGR, annualized volatility, maximum drawdown, Sharpe ratio, and beta.
- Run a reproducible bootstrap experiment using historical daily returns to explore a range of hypothetical outcomes.
- Download portfolio histories and asset statistics for further analysis.

## Example output

![Historical performance and scenario analysis using synthetic data](docs/demo-results.png)

*Reproducible example generated from synthetic data, not a screenshot of the live dashboard.*

## Getting started

Python 3.11 or 3.12 is recommended.

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/jorgemarinajgh-a11y/investment-strategy-analyzer.git
cd investment-strategy-analyzer
python -m venv .venv
```

If you are reviewing an open pull request, check out its development branch before running the app so the code matches the features described here.

Activate the environment:

```bash
source .venv/bin/activate
```

On Windows, use `.venv\Scripts\activate` instead.

Install the dependencies and launch the app:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open the local Streamlit address shown in the terminal and select a module from the sidebar.

### Data sources

The historical modules offer two modes:

| Mode | Description |
| --- | --- |
| Synthetic demo | Reproducible simulated prices. No market-data connection required. Ticker labels are illustrative. |
| Yahoo Finance | Historical adjusted closing prices for selected tickers. Requires internet access; availability depends on the provider. |

The default demo mode is useful for exploring the application and testing the calculations without relying on an external data source.

### Command-line interface

Run a historical analysis without opening the dashboard:

```bash
python -m src.main --source demo --period 1y --tickers AAPL MSFT GOOGL --benchmark SPY
```

## Technology and architecture

- **Python** — financial calculations, simulations, and data processing.
- **pandas and NumPy** — time-series alignment, vectorized calculations, and statistical analysis.
- **Streamlit** — interactive dashboard, charts, controls, and CSV downloads.
- **yfinance** — historical adjusted price data.
- **SQLite** — persistent price snapshots and ingestion logs.
- **Matplotlib** — reproducible example visualizations.
- **unittest and GitHub Actions** — automated regression tests and continuous integration.

Historical data workflow:

```text
Yahoo Finance / synthetic demo
              |
   Collect, validate, align
              |
     SQLite price snapshots*
              |
       Historical analysis
     /           |          \
Portfolio     Recurring    Risk and
backtest      deposits     scenarios
     \           |          /
         Streamlit / CLI
```

*Price snapshots are saved by the portfolio dashboard and CLI. The contribution simulator uses the aligned price history directly. The long-term projection module is independent of historical price data.*

| File or directory | Responsibility |
| --- | --- |
| `app.py` | Portfolio research dashboard |
| `pages/1_Savings_and_Investment.py` | Long-term scenario simulator |
| `pages/2_Historical_Contributions.py` | Historical recurring investments and savings comparison |
| `src/data_collection.py` | Data ingestion, validation, demo generation, and SQLite storage |
| `src/analysis.py` | Return and risk metrics, alignment, and benchmark comparisons |
| `src/simulation.py` | Portfolio and recurring contribution backtests, savings, inflation, and bootstrap |
| `src/projections.py` | Constant-rate monthly financial projections |
| `src/main.py` | Command-line interface |
| `tests/` | Calculation tests and dashboard smoke tests |

## Calculation methodology

| Area | Assumptions |
| --- | --- |
| Long-term projections | Effective annual returns and fees are converted to monthly factors. Contributions arrive at month-end, after growth and fees. |
| Historical contributions | The initial investment uses the first common closing price. Monthly deposits use the last observed common close before the next month. The final observed month is excluded from monthly deposits. Fractional shares are assumed. |
| Historical savings and fees | Interest and additional investment fees compound using elapsed calendar days and a 365-day year, before new deposits. Cash and savings have no additional investment fee. |
| Inflation | Purchasing power uses a constant assumed rate, not historical CPI. Historical results are discounted to the beginning of the selected period. Contributions and reported gains remain nominal. |
| Portfolio backtests | Long-only portfolios use custom weights. Monthly rebalancing takes place at the final available close before the next month. Recurring contributions are modeled separately. |
| Contribution risk | Returns remove new end-of-period deposits before dividing by the previous funded balance. Time-weighted return compounds these returns; drawdown measures losses from the peak of that wealth index. Volatility uses 252 observations per year. Unavailable metrics are left blank. |
| Rolling analysis | Compounds deposit-adjusted returns and calculates annualized sample volatility and maximum peak-to-trough loss over a fixed number of observed intervals; incomplete funded windows are excluded. Drawdown resets the wealth index at each window start. Returns are not annualized; volatility uses 252 observations per year. |
| Risk metrics | Daily volatility is annualized with 252 trading days. CAGR uses elapsed calendar time. Sharpe uses daily excess returns and a configurable risk-free rate. |
| Bootstrap | Historical daily returns are sampled independently to generate hypothetical paths, not forecasts or confidence guarantees. |

Price histories are aligned using common observed dates without silently filling missing prices. Adjusted closes approximate reinvested distributions. Demo and live observations remain separate in the database.

## Testing

Run the regression tests locally:

```bash
python -m unittest discover -s tests -v
```

The test suite covers financial calculations, contribution timing, fees, savings interest, inflation, risk metrics, and dashboard smoke tests. GitHub Actions also runs the test suite and the demo CLI workflow.

## Roadmap

The project is under active development. Upcoming improvements include:

- More flexible backtesting periods.
- Transaction costs and historical inflation data.
- Data ingestion monitoring and additional quality checks.
- A public demo and updated dashboard screenshots.

## Limitations

This is an educational research tool. It does not execute trades, recommend assets, or predict future returns. Historical and synthetic results are not guarantees of future performance. Taxes, transaction costs, slippage, currency conversion, and individual product terms are not modeled. Constant-rate scenarios and independent return resampling simplify how financial markets behave.

## License

MIT — see [LICENSE](LICENSE).
