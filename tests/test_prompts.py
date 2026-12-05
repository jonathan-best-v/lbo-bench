import json
import os
import subprocess
import sys
import tempfile
import unittest

from tests.helpers import ROOT, load_cases

ADDED = (
    " Cash available for debt repayment equals EBITDA less capital expenditures,"
    " the change in net working capital, levered taxes, and interest, floored at"
    " zero. Mandatory amortization is limited by the cash available that year and"
    " is paid on Tranche A before Tranche B. Any unpaid amortization remains in"
    " the debt balance."
)
ANCHOR = "There are no interim sponsor distributions."


def load_v1_1():
    with open(os.path.join(ROOT, "data", "prompts-v1.1.jsonl"), encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


class PromptVersionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases()
        cls.v1_1 = load_v1_1()

    def test_same_cases_in_same_order(self):
        self.assertEqual([c["case_id"] for c in self.cases], [r["case_id"] for r in self.v1_1])
        self.assertTrue(all(r["prompt_version"] == "1.1" for r in self.v1_1))

    def test_v1_1_only_adds_the_stated_conventions(self):
        for case, rec in zip(self.cases, self.v1_1):
            expected = case["prompt"].replace(ANCHOR, ANCHOR + ADDED)
            self.assertEqual(rec["prompt"], expected, case["case_id"])
            self.assertEqual(rec["prompt"].count("and interest, floored at zero."), 1)

    def test_v1_0_prompts_are_unchanged(self):
        for case in self.cases:
            self.assertNotIn("Any unpaid amortization", case["prompt"])
            self.assertEqual(len(case["prompt"].split()), 279)

    def test_export_writes_one_file_per_case(self):
        script = os.path.join(ROOT, "scripts", "export_prompts.py")
        for version, needle in (("1.1", "Any unpaid amortization"), ("1.0", None)):
            with tempfile.TemporaryDirectory() as out:
                subprocess.run([sys.executable, script, out, "--version", version],
                               check=True, capture_output=True)
                files = sorted(os.listdir(out))
                self.assertEqual(len(files), 100)
                with open(os.path.join(out, "LBO-001.txt"), encoding="utf-8") as fh:
                    text = fh.read()
                if needle:
                    self.assertIn(needle, text)
                else:
                    self.assertNotIn("Any unpaid amortization", text)


if __name__ == "__main__":
    unittest.main()
