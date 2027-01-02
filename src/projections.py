from dataclasses import dataclass
from math import isfinite
import pandas as pd


@dataclass(frozen=True)
class Scenario:
    name: str
    annual_return: float
    annual_fee: float = 0.0

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Scenario name cannot be empty.")
        if not isfinite(self.annual_return) or self.annual_return <= -1:
            raise ValueError("Annual return must be greater than -100%.")
        if not isfinite(self.annual_fee) or not 0 <= self.annual_fee < 1:
            raise ValueError("Annual fee must be between 0% and 100% (exclusive).")


def project(initial, monthly, months, scenario, inflation=0):
    if not all(isfinite(x) and x >= 0 for x in (initial, monthly)):
        raise ValueError("Contributions must be finite and nonnegative.")
    if not isinstance(months, int) or isinstance(months, bool) or not 1 <= months <= 600:
        raise ValueError("Horizon must be between 1 and 600 months.")
    if not isfinite(inflation) or inflation <= -1:
        raise ValueError("Inflation must be greater than -100%.")

    growth = (1 + scenario.annual_return) ** (1 / 12)
    fee_factor = (1 - scenario.annual_fee) ** (1 / 12)
    inflation_factor = (1 + inflation) ** (1 / 12)
    balance = initial
    no_fee_balance = initial
    contributed = initial
    total_fees = 0.0
    rows = [(0, balance, balance, contributed, 0.0, 0.0, 0.0)]

    for month in range(1, months + 1):
        gross_balance = balance * growth
        fee = gross_balance * (1 - fee_factor)
        balance = gross_balance * fee_factor + monthly
        no_fee_balance = no_fee_balance * growth + monthly
        contributed += monthly
        total_fees += fee
        try:
            real_value = balance / inflation_factor ** month
        except (OverflowError, ZeroDivisionError) as error:
            raise ValueError("Projection exceeds the supported numeric range.") from error
        rows.append((month, balance, real_value, contributed, balance - contributed,
                     total_fees, no_fee_balance - balance))

    columns = ["Month", "Balance", "Real value", "Contributed", "Net gain",
               "Fees paid", "Fee impact"]
    result = pd.DataFrame(rows, columns=columns).set_index("Month")
    if not result.map(isfinite).all().all():
        raise ValueError("Projection exceeds the supported numeric range.")
    return result


def compare_scenarios(initial, monthly, months, scenarios, inflation=0, target=None):
    if not scenarios:
        raise ValueError("At least one scenario is required.")
    if len({s.name.casefold().strip() for s in scenarios}) != len(scenarios):
        raise ValueError("Scenario names must be unique.")
    if target is not None and (not isfinite(target) or target <= 0):
        raise ValueError("Savings target must be positive.")

    projections = {}
    summary = []
    for scenario in scenarios:
        history = project(initial, monthly, months, scenario, inflation)
        projections[scenario.name] = history
        final = history.iloc[-1]
        reached = history.index[history["Balance"] >= target] if target is not None else []
        summary.append({
            "Scenario": scenario.name,
            "Ending balance": final["Balance"],
            "Today's purchasing power": final["Real value"],
            "Total contributions": final["Contributed"],
            "Net gain": final["Net gain"],
            "Fees paid": final["Fees paid"],
            "Fee impact": final["Fee impact"],
            "Months to target": int(reached[0]) if len(reached) else None,
        })

    return projections, pd.DataFrame(summary).set_index("Scenario")
