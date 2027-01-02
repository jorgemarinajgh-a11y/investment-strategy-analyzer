import unittest
from src.projections import Scenario, project, compare_scenarios


class ProjectionTests(unittest.TestCase):
    def test_idle_cash(self):
        result = project(10000, 200, 240, Scenario("Cash", 0))
        self.assertAlmostEqual(result.iloc[-1]["Balance"], 58000)
        self.assertEqual(result.iloc[-1]["Net gain"], 0)

    def test_effective_annual_return(self):
        result = project(1000, 0, 12, Scenario("Investment", .06))
        self.assertAlmostEqual(result.iloc[-1]["Balance"], 1060)

    def test_month_end_contribution(self):
        result = project(0, 100, 2, Scenario("Growth", 1.01 ** 12 - 1))
        self.assertAlmostEqual(result.iloc[1]["Balance"], 100)
        self.assertAlmostEqual(result.iloc[2]["Balance"], 201)

    def test_real_value(self):
        result = project(1000, 0, 12, Scenario("Cash", 0), .02)
        self.assertAlmostEqual(result.iloc[-1]["Real value"], 1000 / 1.02)

    def test_fees(self):
        result = project(1000, 0, 12, Scenario("Fee", .10, .01))
        self.assertAlmostEqual(result.iloc[-1]["Balance"], 1089)
        self.assertAlmostEqual(result.iloc[-1]["Fee impact"], 11)
        self.assertGreater(result.iloc[-1]["Fees paid"], 0)

    def test_negative_return(self):
        result = project(1000, 0, 12, Scenario("Loss", -.2))
        self.assertAlmostEqual(result.iloc[-1]["Net gain"], -200)

    def test_combined_growth_fees_and_deflation(self):
        annual_return = .10
        annual_fee = .02
        inflation = -.05
        result = project(1000, 100, 12, Scenario("Combined", annual_return, annual_fee), inflation)
        net_factor = ((1 + annual_return) * (1 - annual_fee)) ** (1 / 12)
        gross_factor = (1 + annual_return) ** (1 / 12)
        expected = 1000 * net_factor ** 12 + 100 * sum(net_factor ** i for i in range(12))
        without_fees = 1000 * gross_factor ** 12 + 100 * sum(gross_factor ** i for i in range(12))
        final = result.iloc[-1]
        self.assertAlmostEqual(final["Balance"], expected)
        self.assertAlmostEqual(final["Real value"], expected / (1 + inflation))
        self.assertAlmostEqual(final["Contributed"], 2200)
        self.assertAlmostEqual(final["Net gain"], expected - 2200)
        self.assertAlmostEqual(final["Fee impact"], without_fees - expected)

    def test_extreme_inflation_reports_numeric_range(self):
        for inflation in (-1 + 1e-15, 1e308):
            with self.subTest(inflation=inflation):
                with self.assertRaisesRegex(ValueError, "supported numeric range"):
                    project(1000, 0, 600, Scenario("Cash", 0), inflation)

    def test_target_reached(self):
        histories, summary = compare_scenarios(1000, 100, 12, [Scenario("Cash", 0)], target=1500)
        self.assertEqual(summary.loc["Cash", "Months to target"], 5)
        self.assertEqual(len(histories["Cash"]), 13)

    def test_target_already_reached(self):
        _, summary = compare_scenarios(1000, 0, 12, [Scenario("Cash", 0)], target=1000)
        self.assertEqual(summary.loc["Cash", "Months to target"], 0)

    def test_target_missed(self):
        _, summary = compare_scenarios(1000, 0, 12, [Scenario("Cash", 0)], target=1500)
        self.assertIsNone(summary.loc["Cash", "Months to target"])

    def test_validates_inputs(self):
        for rate in [-1, float("nan")]:
            with self.assertRaises(ValueError):
                Scenario("Invalid", rate)
        with self.assertRaises(ValueError):
            Scenario("Invalid", 0, -.01)
        with self.assertRaises(ValueError):
            project(-1, 100, 12, Scenario("Cash", 0))
        with self.assertRaises(ValueError):
            project(0, 100, 0, Scenario("Cash", 0))
        with self.assertRaises(ValueError):
            compare_scenarios(0, 100, 12, [Scenario("A", 0), Scenario("a", .02)])


if __name__ == "__main__":
    unittest.main()
