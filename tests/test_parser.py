import unittest

from lbo_bench.parser import parse_response
from tests.helpers import load_cases, render_answer


class ParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = load_cases()[0]
        cls.truth = cls.case["ground_truth"]
        cls.years = cls.case["inputs"]["holding_period"]

    def parse(self, text):
        return parse_response(text, self.years)

    def test_complete_canonical_response(self):
        p = self.parse(render_answer(self.truth))
        self.assertTrue(all(e.ok for e in p.values()))
        self.assertAlmostEqual(p["purchase_ev"].value, self.truth["purchase_ev"], places=3)
        self.assertEqual(len(p["ebitda_by_year"].value), self.years)

    def test_currency_symbols_and_thousands_separators(self):
        p = self.parse("Purchase Enterprise Value ($mm): $2,595.55")
        self.assertEqual(p["purchase_ev"].value, 2595.55)

    def test_parenthetical_negative(self):
        p = self.parse("Debt Balance at Exit ($mm): (1,015.65)")
        self.assertEqual(p["debt_at_exit"].value, -1015.65)

    def test_minus_sign_negative(self):
        p = self.parse("Investor IRR (%): -12.5%")
        self.assertAlmostEqual(p["irr"].value, -0.125)

    def test_irr_percent_sign(self):
        self.assertAlmostEqual(self.parse("Investor IRR (%): 15.23%")["irr"].value, 0.1523)

    def test_irr_bare_percentage(self):
        self.assertAlmostEqual(self.parse("Investor IRR (%): 15.23")["irr"].value, 0.1523)

    def test_irr_decimal_rate(self):
        self.assertAlmostEqual(self.parse("Investor IRR (%): 0.1523")["irr"].value, 0.1523)

    def test_irr_total_loss(self):
        self.assertAlmostEqual(self.parse("Investor IRR (%): -100%")["irr"].value, -1.0)
        self.assertAlmostEqual(self.parse("Investor IRR (%): -100.00")["irr"].value, -1.0)

    def test_multiple_suffix(self):
        self.assertEqual(self.parse("Money-on-Money Multiple (x): 1.88x")["moic"].value, 1.88)

    def test_zero_is_a_value_not_missing(self):
        p = self.parse("Exit Equity Value ($mm): 0")
        self.assertTrue(p["exit_equity"].ok)
        self.assertEqual(p["exit_equity"].value, 0.0)

    def test_missing_label(self):
        p = self.parse("Purchase Enterprise Value ($mm): 100")
        self.assertEqual(p["moic"].status, "missing")
        self.assertIsNone(p["moic"].value)

    def test_range_is_not_a_point_estimate(self):
        self.assertEqual(self.parse("Exit Equity Value ($mm): 120 to 130")["exit_equity"].status, "range")
        self.assertEqual(self.parse("Exit Equity Value ($mm): between 120 and 130")["exit_equity"].status, "range")
        self.assertEqual(self.parse("Exit Equity Value ($mm): 120-130")["exit_equity"].status, "range")

    def test_refusal(self):
        p = self.parse("Investor IRR (%): cannot be determined")
        self.assertEqual(p["irr"].status, "refusal")

    def test_empty_value_is_unparseable(self):
        self.assertEqual(self.parse("Exit Equity Value ($mm):")["exit_equity"].status, "unparseable")

    def test_comma_separated_vector(self):
        p = self.parse("EBITDA by Year ($mm): 225.7, 225.7, 225.7, 225.7, 225.7")
        self.assertEqual(p["ebitda_by_year"].value, [225.7] * 5)

    def test_semicolon_separated_vector_with_thousands(self):
        p = self.parse("EBITDA by Year ($mm): 1,225.7; 1,300.0; 1,400.5; 1,500.0; 1,600.0")
        self.assertEqual(p["ebitda_by_year"].value, [1225.7, 1300.0, 1400.5, 1500.0, 1600.0])

    def test_vector_without_spaces(self):
        p = self.parse("EBITDA by Year ($mm): 225.7,225.7,225.7,225.7,225.7")
        self.assertEqual(p["ebitda_by_year"].value, [225.7] * 5)

    def test_vector_with_negative_values(self):
        p = self.parse("Cash Available for Debt Repayment by Year ($mm): 10.5, -3.2, (4.0), 0, 2")
        self.assertEqual(p["cash_available_by_year"].value, [10.5, -3.2, -4.0, 0.0, 2.0])

    def test_markdown_emphasis_and_bullets(self):
        p = self.parse("- **Purchase Enterprise Value ($mm):** 2,595.55\n- **Money-on-Money Multiple (x):** 1.00x")
        self.assertEqual(p["purchase_ev"].value, 2595.55)
        self.assertEqual(p["moic"].value, 1.0)

    def test_label_without_unit_suffix(self):
        self.assertEqual(self.parse("Purchase Enterprise Value: 2595.55")["purchase_ev"].value, 2595.55)

    def test_last_occurrence_wins(self):
        p = self.parse("Exit Equity Value ($mm): 10\nsome text\nExit Equity Value ($mm): 20")
        self.assertEqual(p["exit_equity"].value, 20.0)

    def test_two_numbers_on_a_scalar_line_is_unparseable(self):
        self.assertEqual(self.parse("Exit Equity Value ($mm): 120 or 130")["exit_equity"].status, "unparseable")

    def test_empty_and_none_input(self):
        for text in ("", None):
            p = parse_response(text, 5)
            self.assertTrue(all(e.status == "missing" for e in p.values()))


if __name__ == "__main__":
    unittest.main()
