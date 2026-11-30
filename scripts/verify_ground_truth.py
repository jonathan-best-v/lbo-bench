"""Recompute every case with the Python engine and compare it to the stored
ground truth.

    python scripts/verify_ground_truth.py

Exits with status 0 and prints VERIFIED when every value agrees.
"""

from __future__ import annotations

import sys

from _common import load_cases
from lbo_bench.engine import CaseInputs, solve
from lbo_bench.scoring import CATEGORIES

REL_TOL = 1e-8


def to_inputs(ins: dict) -> CaseInputs:
    fields = {k: v for k, v in ins.items() if k != "total_debt_turns"}
    return CaseInputs(**fields)


def main() -> int:
    cases = load_cases()
    comparisons = mismatches = 0
    for case in cases:
        calc = solve(to_inputs(case["inputs"])).as_dict()
        for cat in CATEGORIES:
            a, b = calc[cat], case["ground_truth"][cat]
            pairs = zip(a, b) if isinstance(b, list) else [(a, b)]
            if isinstance(b, list) and len(a) != len(b):
                mismatches += 1
            for x, y in pairs:
                comparisons += 1
                if abs(x - y) > REL_TOL * max(1.0, abs(y)):
                    mismatches += 1
                    print(f"MISMATCH {case['case_id']} {cat}: engine {x} stored {y}")
    result = "VERIFIED" if mismatches == 0 else "FAILED"
    print(f"{result}. {len(cases)} cases, {comparisons} comparisons, "
          f"{mismatches} mismatches, relative tolerance {REL_TOL:g}")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
