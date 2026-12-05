"""Score a set of model responses against the benchmark.

Responses can be supplied in either form:

1. A JSONL file with one object per line: {"case_id": "LBO-001", "response": "..."}
2. A directory of text files named by case ID, for example LBO-001.txt

    python scripts/score.py path/to/responses.jsonl --name my-model
    python scripts/score.py path/to/response_dir --out results/my-model

A case with no response is scored incorrect. Optional --currency-tol sets the
relative currency tolerance (default 0.001, which is 0.1%). --prompt-version
records which prompt set produced the responses (default 1.1). The ground truth
is the same for both versions.
"""

from __future__ import annotations

import argparse
import csv
import json
import os

from _common import CURRENT_PROMPT_VERSION, PROMPT_FILES, load_cases
from lbo_bench.scoring import CATEGORIES, CURRENCY_REL_TOL, score_case, summarize


def load_responses(path: str) -> dict:
    responses = {}
    if os.path.isdir(path):
        for name in os.listdir(path):
            stem, ext = os.path.splitext(name)
            if ext.lower() in (".txt", ".md"):
                with open(os.path.join(path, name), encoding="utf-8") as fh:
                    responses[stem] = fh.read()
    else:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    responses[rec["case_id"]] = rec.get("response") or ""
    return responses


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("responses", help="JSONL file or directory of <case_id>.txt files")
    ap.add_argument("--name", default="model", help="label for the model being scored")
    ap.add_argument("--out", default=None, help="output path prefix for the CSV and JSON")
    ap.add_argument("--currency-tol", type=float, default=CURRENCY_REL_TOL)
    ap.add_argument("--prompt-version", default=CURRENT_PROMPT_VERSION, choices=sorted(PROMPT_FILES))
    args = ap.parse_args()

    cases = load_cases()
    responses = load_responses(args.responses)
    scored = [score_case(responses.get(c["case_id"]), c, args.currency_tol) for c in cases]
    summary = summarize(scored)
    summary["model"] = args.name
    summary["prompt_version"] = args.prompt_version
    summary["currency_rel_tol"] = args.currency_tol
    summary["cases_without_response"] = sum(c["case_id"] not in responses for c in cases)

    print(f"Model: {args.name}  (prompt version {args.prompt_version})")
    print(f"Full-case accuracy: {summary['full_case_correct']} of {summary['cases']} "
          f"({summary['full_case_accuracy']:.1%})")
    for tier, t in summary["by_tier"].items():
        print(f"  Tier {tier}: {t['correct']} of {t['cases']}")
    print(f"  Adverse cases: {summary['adverse']['correct']} of {summary['adverse']['cases']}")
    print("Line-item accuracy:")
    for cat in CATEGORIES:
        print(f"  {cat:<24} {summary['line_item_accuracy'][cat]:.1%}")
    print("Primary error origin:")
    for cat, n in summary["primary_error_origin"].items():
        print(f"  {cat:<24} {n}")

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out + ".json", "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        with open(args.out + ".csv", "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["case_id", "tier", "adverse", "full_correct", "primary_error_origin"]
                       + [f"{c}_correct" for c in CATEGORIES]
                       + [f"{c}_status" for c in CATEGORIES])
            for r in scored:
                w.writerow([r["case_id"], r["tier"], r["adverse"], r["full_correct"],
                            r["primary_error_origin"] or ""]
                           + [r["correct"][c] for c in CATEGORIES]
                           + [r["status"][c] for c in CATEGORIES])
        print(f"Wrote {args.out}.json and {args.out}.csv")


if __name__ == "__main__":
    main()
