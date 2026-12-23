import unittest
import numpy as np
import pandas as pd

from src.simulation import recurring_backtest, select_price_window


class RecurringBacktestTests(unittest.TestCase):
    def setUp(self):
        dates = pd.to_datetime(["2025-01-02", "2025-01-31", "2025-02-28", "2025-03-03"])
        self.prices = pd.DataFrame({"A": [10, 20, 10, 30], "B": [10, 10, 10, 10]}, index=dates)

    def test_fractional_shares_and_month_end_deposits(self):
        balances, contributed, deposits = recurring_backtest(self.prices, 100, 50)
        np.testing.assert_allclose(deposits, [0, 50, 50, 0])
        np.testing.assert_allclose(contributed, [100, 150, 200, 200])
        np.testing.assert_allclose(balances["A"], [100, 250, 175, 525])
        np.testing.assert_allclose(balances["B"], contributed)

    def test_zero_monthly_contribution(self):
        balances, contributed, _ = recurring_backtest(self.prices, 100, 0)
        np.testing.assert_allclose(balances["A"], [100, 200, 100, 300])
        np.testing.assert_allclose(contributed, 100)

    def test_no_initial_contribution(self):
        balances, contributed, _ = recurring_backtest(self.prices, 0, 50)
        self.assertAlmostEqual(balances["A"].iloc[0], 0)
        self.assertAlmostEqual(balances["A"].iloc[-1], 225)
        self.assertAlmostEqual(contributed.iloc[-1], 100)

    def test_no_deposit_in_incomplete_final_month(self):
        prices = self.prices.iloc[:2]
        _, contributed, deposits = recurring_backtest(prices, 100, 50)
        self.assertEqual(deposits.sum(), 0)
        self.assertEqual(contributed.iloc[-1], 100)

    def test_missing_month_is_rejected(self):
        with self.assertRaises(ValueError):
            recurring_backtest(self.prices.iloc[[0, -1]], 100, 50)

    def test_custom_window_uses_only_selected_trading_days(self):
        selected = select_price_window(self.prices, "2025-01-03", "2025-03-02")
        balances, contributions, deposits = recurring_backtest(selected, 100, 50)
        self.assertEqual(list(selected.index), list(self.prices.index[1:3]))
        np.testing.assert_allclose(balances["A"], [150, 75])
        np.testing.assert_allclose(contributions, [150, 150])

    def test_custom_window_rejects_invalid_dates(self):
        for start, end in [("2025-03-02", "2025-01-03"),
                           ("2025-01-01", "2025-03-03"),
                           ("2025-01-02", "2025-01-03")]:
            with self.assertRaises(ValueError):
                select_price_window(self.prices, start, end)

    def test_annual_fee_on_flat_prices(self):
        dates = pd.date_range("2025-01-01", "2026-01-01", freq="D")
        prices = pd.DataFrame({"A": 10.0}, index=dates)
        balances, contributed, _ = recurring_backtest(prices, 1000, 0, annual_fee=0.01)
        self.assertAlmostEqual(balances["A"].iloc[-1], 990)
        self.assertEqual(contributed.iloc[-1], 1000)

    def test_fee_applies_before_new_deposits(self):
        balances, contributed, deposits = recurring_backtest(self.prices, 100, 50, annual_fee=0.1)
        factor = 0.9 ** (29 / 365)
        self.assertAlmostEqual(balances["A"].iloc[1], 200 * factor + 50)
        self.assertAlmostEqual(balances["B"].iloc[1], 100 * factor + 50)
        np.testing.assert_allclose(contributed, [100, 150, 200, 200])
        np.testing.assert_allclose(deposits, [0, 50, 50, 0])

    def test_zero_fee_matches_default(self):
        default = recurring_backtest(self.prices, 100, 50)
        explicit = recurring_backtest(self.prices, 100, 50, annual_fee=0)
        pd.testing.assert_frame_equal(default[0], explicit[0])

    def test_invalid_annual_fee(self):
        for fee in [-0.01, 1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                recurring_backtest(self.prices, 100, 50, annual_fee=fee)

    def test_invalid_inputs(self):
        for initial, monthly in [(-1, 50), (100, -1), (0, 0), (float("nan"), 50)]:
            with self.assertRaises(ValueError):
                recurring_backtest(self.prices, initial, monthly)
        with self.assertRaises(ValueError):
            recurring_backtest(self.prices.iloc[::-1], 100, 50)
        with self.assertRaises(ValueError):
            recurring_backtest(self.prices * 0, 100, 50)


if __name__ == "__main__":
    unittest.main()
