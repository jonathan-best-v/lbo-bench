"""Rebuild data/cases.jsonl from data/LBO-Cases-100.xlsx.

Each record holds the case inputs, the exact prompt string, and the eleven
ground truth outputs. Requires openpyxl.

    python scripts/build_dataset.py
"""

from __future__ import annotations

import json

from _common import CASES_JSONL, WORKBOOK

INPUT_KEYS = [
    "ltm_revenue", "ltm_ebitda", "growth", "capex_pct_revenue", "da_pct_revenue",
    "nwc_pct_revenue_change", "tax_rate", "entry_multiple", "total_debt_turns",
    "tranche_a_turns", "tranche_a_rate", "tranche_a_amort", "tranche_b_turns",
    "tranche_b_rate", "tranche_b_amort", "cash_sweep", "transaction_fees",
    "financing_fees", "exit_multiple", "holding_period",
]
TIERS = {"Tier 1 - Simple": 1, "Tier 2 - Intermediate": 2, "Tier 3 - Complex": 3}


def main() -> None:
    import openpyxl

    wb = openpyxl.load_workbook(WORKBOOK, data_only=True)
    inputs = list(wb["Case Inputs"].iter_rows(min_row=2, values_only=True))
    prompts = {r[0]: r for r in wb["Prompts"].iter_rows(min_row=2, values_only=True)}
    truth = {r[0]: r for r in wb["Ground Truth"].iter_rows(min_row=2, values_only=True)}

    with open(CASES_JSONL, "w", encoding="utf-8", newline="\n") as fh:
        for row in inputs:
            case_id, tier_name, adverse = row[0], row[1], row[2]
            ins = dict(zip(INPUT_KEYS, row[3:]))
            years = int(ins["holding_period"])
            ins["holding_period"] = years
            g = truth[case_id]
            record = {
                "case_id": case_id,
                "tier": TIERS[tier_name],
                "tier_name": tier_name,
                "adverse": adverse == "Yes",
                "inputs": ins,
                "prompt": prompts[case_id][4],
                "ground_truth": {
                    "purchase_ev": g[1],
                    "initial_debt": g[2],
                    "sponsor_equity": g[3],
                    "ebitda_by_year": list(g[4:4 + years]),
                    "ufcf_by_year": list(g[11:11 + years]),
                    "cash_available_by_year": list(g[18:18 + years]),
                    "debt_at_exit": g[25],
                    "exit_ev": g[26],
                    "exit_equity": g[27],
                    "irr": g[28],
                    "moic": g[29],
                },
            }
            fh.write(json.dumps(record) + "\n")
    print(f"Wrote {len(inputs)} cases to {CASES_JSONL}")


if __name__ == "__main__":
    main()
