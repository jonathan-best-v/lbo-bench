# Changelog

## 1.1.0

- Added the version 1.1 prompt set in `data/prompts-v1.1.jsonl`. It states two conventions that version 1.0 left implicit: cash available for debt repayment is floored at zero, and mandatory amortization is limited by the cash available that year. It also defines cash available for debt repayment. The ground truth is unchanged.
- `scripts/export_prompts.py` writes version 1.1 by default. Use `--version 1.0` for the paper's prompts.
- `scripts/score.py` records the prompt version with `--prompt-version`.
- Added contributor steps and a results template to CONTRIBUTING.md, and an issue form for claiming a run.

## 1.0.0

- First public release: 100 cases, version 1.0 prompts, ground truth, reference engine, parser, scorer, and tests.
