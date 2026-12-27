"""Command line entry point: python -m src.main --source demo."""
import argparse
from .analysis import align_prices, metrics_table
from .data_collection import collect, save_snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["demo", "live"], default="demo")
    parser.add_argument("--period", choices=["6mo", "1y", "2y", "5y"], default="1y")
    parser.add_argument("--tickers", nargs="+", default=["AAPL", "MSFT", "GOOGL", "SPY"])
    parser.add_argument("--benchmark", default="SPY")
    args = parser.parse_args()
    tickers = [t.upper() for t in args.tickers] + [args.benchmark.upper()]
    prices = align_prices(collect(tickers, args.period, args.source))
    save_snapshot(prices, args.source, args.period)
    print(f"{args.source.upper()} | {prices.index[0].date()} to {prices.index[-1].date()}")
    print(metrics_table(prices, args.benchmark.upper()).round(2).to_string())


if __name__ == "__main__":
    main()
