import unittest

from lbo_bench.scoring import CATEGORIES, score_case, summarize
from tests.helpers import load_cases, render_answer


class ScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases()
        cls.case = next(c for c in cls.cases if c["case_id"] == "LBO-090")
        cls.truth = cls.case["ground_truth"]

    def test_ground_truth_scores_every_case_correct(self):
        scored = [score_case(render_answer(c["ground_truth"]), c) for c in self.cases]
        summary = summarize(scored)
        self.assertEqual(summary["full_case_correct"], 100)
        self.assertEqual(summary["adverse"], {"cases": 10, "correct": 10})
        self.assertEqual(summary["primary_error_origin"], {})

    def test_currency_tolerance_boundary(self):
        t = self.truth["purchase_ev"]
        inside = score_case(render_answer(self.truth, purchase_ev=t * 1.0009), self.case)
        outside = score_case(render_answer(self.truth, purchase_ev=t * 1.0011), self.case)
        self.assertTrue(inside["correct"]["purchase_ev"])
        self.assertFalse(outside["correct"]["purchase_ev"])
        self.assertEqual(outside["primary_error_origin"], "purchase_ev")

    def test_irr_tolerance_is_ten_basis_points(self):
        t = self.truth["irr"]
        self.assertTrue(score_case(render_answer(self.truth, irr=t + 0.0009), self.case)["correct"]["irr"])
        self.assertFalse(score_case(render_answer(self.truth, irr=t + 0.0011), self.case)["correct"]["irr"])

    def test_moic_tolerance_is_one_hundredth(self):
        t = self.truth["moic"]
        self.assertTrue(score_case(render_answer(self.truth, moic=t + 0.009), self.case)["correct"]["moic"])
        self.assertFalse(score_case(render_answer(self.truth, moic=t + 0.011), self.case)["correct"]["moic"])

    def test_vector_length_must_match_holding_period(self):
        short = self.truth["ebitda_by_year"][:-1]
        r = score_case(render_answer(self.truth, ebitda_by_year=short), self.case)
        self.assertFalse(r["correct"]["ebitda_by_year"])

    def test_one_wrong_vector_element_fails_the_category(self):
        vec = list(self.truth["ufcf_by_year"])
        vec[2] *= 1.05
        r = score_case(render_answer(self.truth, ufcf_by_year=vec), self.case)
        self.assertFalse(r["correct"]["ufcf_by_year"])
        self.assertEqual(r["primary_error_origin"], "ufcf_by_year")

    def test_primary_error_origin_is_earliest_failure(self):
        r = score_case(
            render_answer(self.truth, debt_at_exit=self.truth["debt_at_exit"] * 1.2,
                          exit_equity=self.truth["exit_equity"] * 0.8, irr=0.0, moic=0.0),
            self.case,
        )
        self.assertFalse(r["full_correct"])
        self.assertEqual(r["primary_error_origin"], "debt_at_exit")

    def test_missing_response_is_incorrect(self):
        r = score_case(None, self.case)
        self.assertFalse(r["full_correct"])
        self.assertEqual(r["primary_error_origin"], CATEGORIES[0])
        self.assertEqual(len(r["nonresponse_categories"]), 11)

    def test_zero_ground_truth_uses_absolute_floor(self):
        zero_case = next(c for c in self.cases if c["ground_truth"]["exit_equity"] == 0)
        truth = zero_case["ground_truth"]
        ok = score_case(render_answer(truth, exit_equity=0.005), zero_case)
        bad = score_case(render_answer(truth, exit_equity=0.5), zero_case)
        self.assertTrue(ok["correct"]["exit_equity"])
        self.assertFalse(bad["correct"]["exit_equity"])

    def test_total_loss_case_scores_correct_when_reported_as_minus_100(self):
        zero_case = next(c for c in self.cases if c["ground_truth"]["exit_equity"] == 0)
        r = score_case(render_answer(zero_case["ground_truth"]), zero_case)
        self.assertTrue(r["full_correct"])

    def test_wider_currency_tolerance_can_be_supplied(self):
        t = self.truth["exit_ev"]
        text = render_answer(self.truth, exit_ev=t * 1.004)
        self.assertFalse(score_case(text, self.case)["correct"]["exit_ev"])
        self.assertTrue(score_case(text, self.case, currency_rel_tol=0.01)["correct"]["exit_ev"])


if __name__ == "__main__":
    unittest.main()
