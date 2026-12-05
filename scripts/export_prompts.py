"""Write each prompt to its own text file, ready to paste or send to a model.

    python scripts/export_prompts.py prompts_out/
    python scripts/export_prompts.py prompts_out/ --version 1.0

Version 1.1 is the default. Version 1.0 is the set used in the paper.
"""

from __future__ import annotations

import argparse
import os

from _common import CURRENT_PROMPT_VERSION, PROMPT_FILES, load_prompts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", nargs="?", default="prompts_out")
    ap.add_argument("--version", default=CURRENT_PROMPT_VERSION, choices=sorted(PROMPT_FILES))
    args = ap.parse_args()

    prompts = load_prompts(args.version)
    os.makedirs(args.out, exist_ok=True)
    for case_id, prompt in prompts.items():
        with open(os.path.join(args.out, case_id + ".txt"), "w", encoding="utf-8") as fh:
            fh.write(prompt)
    print(f"Wrote {len(prompts)} version {args.version} prompts to {args.out}")


if __name__ == "__main__":
    main()
