"""Write each prompt to its own text file, ready to paste or send to a model.

    python scripts/export_prompts.py prompts_out/
"""

from __future__ import annotations

import os
import sys

from _common import load_cases


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else "prompts_out"
    os.makedirs(out, exist_ok=True)
    cases = load_cases()
    for case in cases:
        with open(os.path.join(out, case["case_id"] + ".txt"), "w", encoding="utf-8") as fh:
            fh.write(case["prompt"])
    print(f"Wrote {len(cases)} prompts to {out}")


if __name__ == "__main__":
    main()
