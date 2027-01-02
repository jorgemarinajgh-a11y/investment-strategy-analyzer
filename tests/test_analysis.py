import sqlite3
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

from src.analysis import align_prices, calculate_return, calculate_volatility, contribution_metrics, drawdown, metrics, normalize_prices, relative_performance, rolling_contribution_returns, rolling_contribution_volatility, rolling_contribution_drawdown
from src.data_collection import demo_close, clean_close, save_snapshot
from src.simulation import simulator, simulate_all, portfolio_value, bootstrap_scenarios


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.dates = pd.to_datetime(["2025-01-30", "2025-01-31", "2025-02-03", "2025-02-04"])
        self.a = pd.Series([100., 120., 90., 110.], index=self.dates)
        self.b = pd.Series([100., 100., 100., 100.], index=self.dates)
        self.prices = pd.DataFrame({"A": self.a, "B": self.b})

    def test_contributions_do_not_create_returns(self):
        contributed = pd.Series([100., 200., 300., 400.], index=self.dates)
        balances = pd.DataFrame({"Cash": contributed})
        result = contribution_metrics(balances, contributed)
        np.testing.assert_allclose(result.loc["Cash"], [0, 0, 0])

    def test_risk_metrics_remove_month_end_deposits(self):
        contributed = pd.Series([100., 150., 150., 200.], index=self.dates)
        balances = pd.DataFrame({"A": [100., 130., 156., 206.]}, index=self.dates)
        result = contribution_metrics(balances, contributed).loc["A"]
        daily = pd.Series([-0.2, 0.2, 0.0])
        self.assertAlmostEqual(result["Time-weighted return (%)"], -4)
        self.assertAlmostEqual(result["Max drawdown (%)"], -20)
        self.assertAlmostEqual(result["Annual volatility (%)"], daily.std() * np.sqrt(252) * 100)

    def test_risk_metrics_start_after_first_funded_observation(self):
        contributed = pd.Series([0., 0., 100., 100.], index=self.dates)
        balances = pd.DataFrame({"A": [0., 0., 100., 110.]}, index=self.dates)
        result = contribution_metrics(balances, contributed).loc["A"]
        self.assertAlmostEqual(result["Time-weighted return (%)"], 10)
        self.assertAlmostEqual(result["Max drawdown (%)"], 0)
        self.assertTrue(np.isnan(result["Annual volatility (%)"]))
        empty = contribution_metrics(balances.iloc[:3], contributed.iloc[:3])
        self.assertTrue(empty.isna().all().all())

    def test_rolling_returns_compound_without_deposits(self):
        contributed = pd.Series([100., 150., 150., 200.], index=self.dates)
        balances = pd.DataFrame({"A": [100., 130., 156., 206.], "Cash": contributed})
        result = rolling_contribution_returns(balances, contributed, 2)
        self.assertTrue(result.iloc[:2].isna().all().all())
        np.testing.assert_allclose(result["A"].iloc[2:], [-4, 20])
        np.testing.assert_allclose(result["Cash"].iloc[2:], [0, 0])

    def test_rolling_returns_require_full_funded_window(self):
        contributed = pd.Series([0., 0., 100., 100.], index=self.dates)
        balances = pd.DataFrame({"A": [0., 0., 100., 110.]}, index=self.dates)
        self.assertTrue(rolling_contribution_returns(balances, contributed, 2).isna().all().all())
        self.assertAlmostEqual(rolling_contribution_returns(balances, contributed, 1).iloc[-1]["A"], 10)
        for window in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                rolling_contribution_returns(balances, contributed, window)

    def test_rolling_volatility_excludes_deposits(self):
        contributed = pd.Series([100., 150., 150., 200.], index=self.dates)
        balances = pd.DataFrame({"A": [100., 130., 156., 206.], "Cash": contributed})
        result = rolling_contribution_volatility(balances, contributed, 2)
        self.assertTrue(result.iloc[:2].isna().all().all())
        expected = [np.std([-.2, .2], ddof=1), np.std([.2, 0.], ddof=1)]
        np.testing.assert_allclose(result["A"].iloc[2:], np.array(expected) * np.sqrt(252) * 100)
        np.testing.assert_allclose(result["Cash"].iloc[2:], [0, 0])

    def test_rolling_volatility_requires_full_funded_window(self):
        contributed = pd.Series([0., 0., 100., 100.], index=self.dates)
        balances = pd.DataFrame({"A": [0., 0., 100., 110.]}, index=self.dates)
        self.assertTrue(rolling_contribution_volatility(balances, contributed, 2).isna().all().all())
        for window in (0, 1, -1, 1.5, True):
            with self.assertRaises(ValueError):
                rolling_contribution_volatility(balances, contributed, window)

    def test_rolling_drawdown_excludes_deposits_and_resets_peak(self):
        contributed = pd.Series([100., 150., 150., 200.], index=self.dates)
        balances = pd.DataFrame({"A": [100., 130., 156., 206.], "Cash": contributed})
        result = rolling_contribution_drawdown(balances, contributed, 2)
        self.assertTrue(result.iloc[:2].isna().all().all())
        np.testing.assert_allclose(result["A"].iloc[2:], [-20, 0], atol=1e-10)
        np.testing.assert_allclose(result["Cash"].iloc[2:], [0, 0], atol=1e-10)
        self.assertAlmostEqual(rolling_contribution_drawdown(balances, contributed, 1)["A"].iloc[1], -20)

    def test_rolling_drawdown_requires_full_funded_window(self):
        contributed = pd.Series([0., 0., 100., 100.], index=self.dates)
        balances = pd.DataFrame({"A": [0., 0., 100., 90.]}, index=self.dates)
        self.assertTrue(rolling_contribution_drawdown(balances, contributed, 2).isna().all().all())
        self.assertAlmostEqual(rolling_contribution_drawdown(balances, contributed, 1)["A"].iloc[-1], -10)
        for window in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                rolling_contribution_drawdown(balances, contributed, window)

    def test_return_and_drawdown(self):
        frame = self.a.to_frame("Close")
        self.assertAlmostEqual(calculate_return(frame), 10)
        self.assertAlmostEqual(drawdown(frame), -25)

    def test_volatility_is_annualized_percent(self):
        expected = self.a.pct_change().dropna().std() * np.sqrt(252) * 100
        self.assertAlmostEqual(calculate_volatility(self.a.to_frame("Close")), expected)

    def test_benchmark_comparison_uses_percent(self):
        data = {"A": self.a.to_frame("Close")}
        self.assertFalse(simulate_all(["A"], 1000, data, 15)["A"][2])
        self.assertTrue(simulate_all(["A"], 1000, data, 5)["A"][2])
        self.assertAlmostEqual(simulator(1000, data["A"])[0], 1100)

    def test_alignment_and_normalization(self):
        aligned = align_prices({"A": self.a, "B": self.b.iloc[1:]})
        self.assertEqual(len(aligned), 3)
        self.assertTrue((normalize_prices(aligned).iloc[0] == 100).all())
        self.assertTrue((relative_performance(aligned, "B")["B"] == 100).all())

    def test_buy_and_hold(self):
        values = portfolio_value(self.prices, {"A": .5, "B": .5}, 1000)
        np.testing.assert_allclose(values, [1000, 1100, 950, 1050])

    def test_monthly_rebalance(self):
        values = portfolio_value(self.prices, {"A": .5, "B": .5}, 1000, "monthly")
        self.assertAlmostEqual(values.iloc[1], 1100)
        self.assertAlmostEqual(values.iloc[2], 962.5)

    def test_invalid_weights(self):
        with self.assertRaises(ValueError):
            portfolio_value(self.prices, {"A": .4, "B": .4})

    def test_sharpe_beta_undefined_for_constant_prices(self):
        result = metrics(self.b, self.b)
        self.assertTrue(np.isnan(result["Sharpe ratio"]))
        self.assertTrue(np.isnan(result["Beta"]))

    def test_bootstrap_seed_and_start(self):
        values = portfolio_value(self.prices, {"A": .5, "B": .5})
        first = bootstrap_scenarios(values, horizon=5, paths=40)
        pd.testing.assert_frame_equal(first, bootstrap_scenarios(values, horizon=5, paths=40))
        self.assertEqual(len(first), 6)
        np.testing.assert_allclose(first.iloc[0], values.iloc[-1])

    def test_clean_close_rejects_bad_prices(self):
        with self.assertRaises(ValueError):
            clean_close(pd.DataFrame({"Close": [0., 1., 2.]}, index=self.dates[:3]))

    def test_demo_consistent_and_sqlite_upsert(self):
        pd.testing.assert_series_equal(demo_close("SPY", "1y"), demo_close("SPY", "2y").iloc[-253:])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "prices.sqlite3"
            save_snapshot(self.prices, "demo", "1y", path)
            save_snapshot(self.prices, "demo", "1y", path)
            save_snapshot(self.prices, "live", "1y", path)
            with sqlite3.connect(path) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM prices").fetchone()[0], 16)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM ingestion_log").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
