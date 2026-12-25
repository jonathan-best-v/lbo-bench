import unittest

from lbo_bench.engine import CaseInputs, solve
from lbo_bench.scoring import CATEGORIES
from tests.helpers import load_cases


def to_inputs(ins):
    return CaseInputs(**{k: v for k, v in ins.items() if k != "total_debt_turns"})


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases()

    def test_case_set_shape(self):
        self.assertEqual(len(self.cases), 100)
        tiers = [c["tier"] for c in self.cases]
        self.assertEqual((tiers.count(1), tiers.count(2), tiers.count(3)), (40, 35, 25))
        self.assertEqual(sum(c["adverse"] for c in self.cases), 10)

    def test_engine_reconciles_with_stored_ground_truth(self):
        comparisons = 0
        for case in self.cases:
            calc = solve(to_inputs(case["inputs"])).as_dict()
            for cat in CATEGORIES:
                a, b = calc[cat], case["ground_truth"][cat]
                if isinstance(b, list):
                    self.assertEqual(len(a), len(b), case["case_id"])
                    pairs = list(zip(a, b))
                else:
                    pairs = [(a, b)]
                for x, y in pairs:
                    comparisons += 1
                    self.assertAlmostEqual(x, y, delta=1e-8 * max(1.0, abs(y)),
                                           msg=f"{case['case_id']} {cat}")
        self.assertEqual(comparisons, 2246)

    def test_flat_case_returns_one_times_money(self):
        # No growth, no repayment, same entry and exit multiple.
        c = CaseInputs(1000, 200, 0, 0, 0, 0, 0.25, 10, 5, 0.08, 0, 0, 0, 0, 0, 0, 0, 10, 5)
        o = solve(c)
        self.assertAlmostEqual(o.purchase_ev, 2000)
        self.assertAlmostEqual(o.initial_debt, 1000)
        self.assertAlmostEqual(o.sponsor_equity, 1000)
        self.assertAlmostEqual(o.debt_at_exit, 1000)
        self.assertAlmostEqual(o.moic, 1.0)
        self.assertAlmostEqual(o.irr, 0.0)

    def test_fees_are_funded_by_sponsor(self):
        c = CaseInputs(1000, 200, 0, 0, 0, 0, 0.25, 10, 5, 0.08, 0, 0, 0, 0, 0, 30, 20, 10, 5)
        self.assertAlmostEqual(solve(c).sponsor_equity, 1050)

    def test_zero_exit_equity_gives_minus_100_percent(self):
        c = CaseInputs(1000, 200, 0, 0, 0, 0, 0.25, 10, 6, 0.08, 0, 0, 0, 0, 0, 0, 0, 5, 5)
        o = solve(c)
        self.assertEqual(o.exit_equity, 0.0)
        self.assertEqual(o.irr, -1.0)
        self.assertEqual(o.moic, 0.0)

    def test_sweep_pays_tranche_a_before_b(self):
        c = CaseInputs(1000, 200, 0, 0, 0, 0, 0.0, 10, 1, 0.05, 0, 3, 0.10, 0, 1.0, 0, 0, 10, 3)
        o = solve(c)
        # Year 1 cash of 130 is swept into Tranche A (200) before Tranche B (600).
        # This assertion also checks interest timing: both charges use opening debt.
        # For example, 10% on $80m opening debt is $8m, versus $6m on $60m closing debt.
        self.assertAlmostEqual(o.cash_available_by_year[0], 200 - 10 - 60)
        self.assertLess(o.debt_at_exit, 800)

    def test_sweep_crosses_tranche_a_boundary(self):
        for sweep, expected_debt, expected_cash_y2 in (
            (3, 8, 7),
            (5, 6, 7.25),
        ):
            with self.subTest(sweep=sweep):
                c = CaseInputs(
                    ltm_revenue=100,
                    ltm_ebitda=8,
                    growth=0,
                    capex_pct_revenue=0,
                    da_pct_revenue=0,
                    nwc_pct_revenue_change=0,
                    tax_rate=0,
                    entry_multiple=10,
                    tranche_a_turns=0.5,
                    tranche_a_rate=0.25,
                    tranche_a_amort=0.25,
                    tranche_b_turns=1,
                    tranche_b_rate=0.125,
                    tranche_b_amort=0,
                    cash_sweep=sweep / 5,
                    transaction_fees=0,
                    financing_fees=0,
                    exit_multiple=10,
                    holding_period=1,
                )
                o = solve(c)
                self.assertAlmostEqual(o.cash_available_by_year[0], 6)
                self.assertAlmostEqual(o.debt_at_exit, expected_debt)
                self.assertAlmostEqual(
                    o.initial_debt - o.debt_at_exit, 1 + sweep
                )

                from dataclasses import replace

                o_y2 = solve(replace(c, holding_period=2))
                self.assertAlmostEqual(
                    o_y2.cash_available_by_year[1], expected_cash_y2
                )

    def test_negative_cash_is_floored_and_repays_nothing(self):
        c = CaseInputs(1000, 100, 0, 0.09, 0, 0, 0.25, 10, 6, 0.12, 0.05, 0, 0, 0, 0, 0, 0, 10, 3)
        o = solve(c)
        self.assertEqual(o.cash_available_by_year, [0.0, 0.0, 0.0])
        self.assertAlmostEqual(o.debt_at_exit, o.initial_debt)


if __name__ == "__main__":
    unittest.main()
