"""Build the version 1.1 prompt set from the version 1.0 prompts.

Version 1.0 is the prompt set used in the paper. It leaves two modeling
conventions implicit that the ground truth applies: cash available for debt
repayment is floored at zero, and mandatory amortization is limited by the cash
available that year. Version 1.1 adds three sentences that state them. Nothing
else in the prompt changes, and the ground truth is the same for both versions.

    python scripts/build_prompts.py
"""

from __future__ import annotations

import json
import os

from _common import DATA_DIR, load_cases

PROMPTS_V1_1 = os.path.join(DATA_DIR, "prompts-v1.1.jsonl")

ANCHOR = "There are no interim sponsor distributions."
ADDED = (
    " Cash available for debt repayment equals EBITDA less capital expenditures,"
    " the change in net working capital, levered taxes, and interest, floored at"
    " zero. Mandatory amortization is limited by the cash available that year and"
    " is paid on Tranche A before Tranche B. Any unpaid amortization remains in"
    " the debt balance."
)


def v1_1_prompt(v1_0_prompt: str) -> str:
    if v1_0_prompt.count(ANCHOR) != 1:
        raise ValueError("Version 1.0 prompt does not contain the anchor sentence exactly once")
    return v1_0_prompt.replace(ANCHOR, ANCHOR + ADDED)


def main() -> None:
    cases = load_cases()
    with open(PROMPTS_V1_1, "w", encoding="utf-8", newline="\n") as fh:
        for case in cases:
            record = {
                "case_id": case["case_id"],
                "prompt_version": "1.1",
                "prompt": v1_1_prompt(case["prompt"]),
            }
            fh.write(json.dumps(record) + "\n")
    print(f"Wrote {len(cases)} version 1.1 prompts to {PROMPTS_V1_1}")


if __name__ == "__main__":
    main()
