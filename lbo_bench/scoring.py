"""Scoring rules.

Primary correctness rule: a case is correct only if all eleven output
categories are correct.

Tolerances
----------
* Currency outputs: within 0.1% relative error.
* Investor IRR: within 10 basis points absolute error.
* Money-on-money multiple: within 0.01x absolute error.
* By-year outputs: the length must equal the holding period and every element
  must satisfy the currency tolerance.

When the ground truth for a currency value is exactly zero, relative error is
undefined. The scorer then accepts an absolute error of up to 0.01 ($mm).

For an incorrect case, the primary error origin is the earliest incorrect
category in dependency order. This keeps one early mistake from being counted
as several independent errors.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from .parser import Extraction, parse_response

# Dependency order. This is also the order of the lines in the prompt.
CATEGORIES = [
    "purchase_ev",
    "initial_debt",
    "sponsor_equity",
    "ebitda_by_year",
    "ufcf_by_year",
    "cash_available_by_year",
    "debt_at_exit",
    "exit_ev",
    "exit_equity",
    "irr",
    "moic",
]
VECTOR_CATEGORIES = {"ebitda_by_year", "ufcf_by_year", "cash_available_by_year"}

CURRENCY_REL_TOL = 0.001      # 0.1%
CURRENCY_ZERO_ABS_TOL = 0.01  # $mm, used only when ground truth is zero
IRR_ABS_TOL = 0.001           # 10 basis points
MOIC_ABS_TOL = 0.01           # 0.01x
_EPS = 1e-12                  # guards floating-point noise at the boundary


def currency_ok(value: float, truth: float, rel_tol: float = CURRENCY_REL_TOL) -> bool:
    if truth == 0:
        return abs(value) <= CURRENCY_ZERO_ABS_TOL + _EPS
    return abs(value - truth) <= rel_tol * abs(truth) + _EPS


def category_ok(category: str, extraction: Extraction, truth,
                currency_rel_tol: float = CURRENCY_REL_TOL) -> bool:
    if not extraction.ok:
        return False
    v = extraction.value
    if category in VECTOR_CATEGORIES:
        if not isinstance(v, list) or len(v) != len(truth):
            return False
        return all(currency_ok(a, b, currency_rel_tol) for a, b in zip(v, truth))
    if isinstance(v, list):
        return False
    if category == "irr":
        return abs(v - truth) <= IRR_ABS_TOL + _EPS
    if category == "moic":
        return abs(v - truth) <= MOIC_ABS_TOL + _EPS
    return currency_ok(v, truth, currency_rel_tol)


def score_case(response_text: Optional[str], case: Dict,
               currency_rel_tol: float = CURRENCY_REL_TOL) -> Dict:
    """Score one response against one case record from data/cases.jsonl."""
    truth = case["ground_truth"]
    holding = int(case["inputs"]["holding_period"])
    parsed = parse_response(response_text, holding)
    correct = {
        c: category_ok(c, parsed[c], truth[c], currency_rel_tol) for c in CATEGORIES
    }
    origin = next((c for c in CATEGORIES if not correct[c]), None)
    nonresponse = [c for c in CATEGORIES if not parsed[c].ok]
    return {
        "case_id": case["case_id"],
        "tier": case["tier"],
        "adverse": case["adverse"],
        "full_correct": origin is None,
        "primary_error_origin": origin,
        "correct": correct,
        "status": {c: parsed[c].status for c in CATEGORIES},
        "nonresponse_categories": nonresponse,
    }


def summarize(scored: Iterable[Dict]) -> Dict:
    """Aggregate scored cases into the headline tables."""
    rows: List[Dict] = list(scored)
    n = len(rows)
    full = sum(r["full_correct"] for r in rows)
    by_tier: Dict[int, Dict[str, int]] = {}
    for r in rows:
        t = by_tier.setdefault(r["tier"], {"cases": 0, "correct": 0})
        t["cases"] += 1
        t["correct"] += int(r["full_correct"])
    adverse = [r for r in rows if r["adverse"]]
    origins: Dict[str, int] = {}
    for r in rows:
        if r["primary_error_origin"]:
            origins[r["primary_error_origin"]] = origins.get(r["primary_error_origin"], 0) + 1
    return {
        "cases": n,
        "full_case_correct": full,
        "full_case_accuracy": full / n if n else 0.0,
        "line_item_accuracy": {
            c: (sum(r["correct"][c] for r in rows) / n if n else 0.0) for c in CATEGORIES
        },
        "by_tier": {k: by_tier[k] for k in sorted(by_tier)},
        "adverse": {"cases": len(adverse), "correct": sum(r["full_correct"] for r in adverse)},
        "primary_error_origin": {c: origins.get(c, 0) for c in CATEGORIES if origins.get(c)},
        "cases_with_nonresponse": sum(bool(r["nonresponse_categories"]) for r in rows),
    }
