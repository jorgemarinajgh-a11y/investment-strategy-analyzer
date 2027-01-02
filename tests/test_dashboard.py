import importlib.util
from datetime import timedelta
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit is not installed")
class DashboardTests(unittest.TestCase):
    def test_savings_page(self):
        from streamlit.testing.v1 import AppTest
        root = Path(__file__).resolve().parents[1]
        app = AppTest.from_file(str(root / "pages" / "1_Savings_and_Investment.py"))
        app.run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "Savings & Investment")
        app.slider[0].set_value(10).run(timeout=20)
        self.assertEqual(len(app.exception), 0)

    def test_historical_contributions(self):
        from streamlit.testing.v1 import AppTest
        root = Path(__file__).resolve().parents[1]
        app = AppTest.from_file(str(root / "pages" / "2_Historical_Contributions.py"))
        app.run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "Historical Contributions")
        start = app.date_input[0].value
        app.date_input[0].set_value(start + timedelta(days=180)).run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        app.number_input[2].set_value(1.0).run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        results = app.dataframe[0].value
        self.assertGreater(results.loc["SPY", "Fee impact ($)"], 0)
        self.assertEqual(results.loc["Cash (no interest)", "Fee impact ($)"], 0)
        app.number_input[3].set_value(3.0).run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        results = app.dataframe[0].value
        cash = results.loc["Cash (no interest)"]
        self.assertLess(cash["Ending purchasing power ($)"], cash["Ending balance ($)"])
        app.number_input[4].set_value(5.0).run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        results = app.dataframe[0].value
        self.assertGreater(results.loc["Savings (with interest)", "Ending balance ($)"],
                           results.loc["Cash (no interest)", "Ending balance ($)"])
        self.assertEqual(results.loc["Savings (with interest)", "Fee impact ($)"], 0)
        risk = app.dataframe[1].value
        self.assertAlmostEqual(risk.loc["Cash (no interest)", "Time-weighted return (%)"], 0)
        self.assertAlmostEqual(risk.loc["Cash (no interest)", "Max drawdown (%)"], 0)
        rolling_window = next(widget for widget in app.selectbox
                              if widget.label == "Rolling window (observations)")
        rolling_window.set_value(63).run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        self.assertIn("Rolling annualized volatility", [header.value for header in app.subheader])
        self.assertIn("Rolling maximum drawdown", [header.value for header in app.subheader])
        app.number_input[1].set_value(0)
        app.button[0].click().run(timeout=20)
        self.assertEqual(len(app.exception), 0)

    def test_historical_dashboard(self):
        from streamlit.testing.v1 import AppTest
        root = Path(__file__).resolve().parents[1]
        app = AppTest.from_file(str(root / "app.py"))
        app.run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "Investment Strategy Analyzer")


if __name__ == "__main__":
    unittest.main()
