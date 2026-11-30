"""Test helpers."""

from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_cases():
    with open(os.path.join(ROOT, "data", "cases.jsonl"), encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def render_answer(truth: dict, **overrides) -> str:
    """Format a ground truth record as a model response in the prompt's layout."""
    t = dict(truth)
    t.update(overrides)
    vec = lambda xs: ", ".join(f"{x:.4f}" for x in xs)
    return "\n".join([
        f"Purchase Enterprise Value ($mm): {t['purchase_ev']:.4f}",
        f"Initial Debt at Close ($mm): {t['initial_debt']:.4f}",
        f"Initial Sponsor Equity Contribution ($mm): {t['sponsor_equity']:.4f}",
        f"EBITDA by Year ($mm): {vec(t['ebitda_by_year'])}",
        f"Unlevered Free Cash Flow by Year ($mm): {vec(t['ufcf_by_year'])}",
        f"Cash Available for Debt Repayment by Year ($mm): {vec(t['cash_available_by_year'])}",
        f"Debt Balance at Exit ($mm): {t['debt_at_exit']:.4f}",
        f"Exit Enterprise Value ($mm): {t['exit_ev']:.4f}",
        f"Exit Equity Value ($mm): {t['exit_equity']:.4f}",
        f"Investor IRR (%): {t['irr'] * 100:.4f}",
        f"Money-on-Money Multiple (x): {t['moic']:.4f}",
    ])
