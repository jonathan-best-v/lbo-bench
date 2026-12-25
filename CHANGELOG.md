# Changelog

## 1.1.0

- Added the version 1.1 prompt set in `data/prompts-v1.1.jsonl`. It states two conventions that version 1.0 left implicit: cash available for debt repayment is floored at zero, and mandatory amortization is limited by the cash available that year. It also defines cash available for debt repayment. The ground truth is unchanged.

### Worked example: partial mandatory amortization

Mandatory principal repayment is the minimum of scheduled principal, outstanding debt, and available cash. Cash available for repayment is floored at zero. Unpaid scheduled principal remains outstanding.

**Practice example (illustrative, not a benchmark case)**

With $20m of opening debt, $5m of scheduled principal, and $3m of available cash:

- Principal paid = min(20, 5, 3) = $3m.
- Unpaid scheduled principal = 5 - 3 = $2m.
- Closing debt = 20 - 3 = $17m.

**Published benchmark example: LBO-043, Year 1**

Using the inputs in `data/cases.jsonl` and the conventions in `lbo_bench/engine.py`, all monetary values are in $mm.

- Opening debt = 106.2 * 6.3 = 669.06.
- Scheduled principal = 669.06 * 0.0487 = 32.583222.
- Revenue = 769.6 * 1.0846 = 834.70816.
- EBITDA = 106.2 * 1.0846 = 115.18452.
- Capex = 834.70816 * 0.0238.
- D&A = 834.70816 * 0.0301.
- Change in NWC = (834.70816 - 769.6) * 0.0389.
- Interest = 669.06 * 0.1031.
- Levered taxes = 0.2966 * max(EBITDA - D&A - interest, 0).
- Available cash = max(EBITDA - capex - change in NWC - levered taxes - interest, 0) = 17.5534278953.

| Year | Opening debt | Scheduled principal | Available cash | Principal paid | Closing debt |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 669.0600 | 32.5832 | 17.5534 | 17.5534 | 651.5066 |

There is no cash sweep in this case. Year 1 cash available agrees with the published ground truth. Displayed values are rounded after calculation.

Version 1.1 makes this repayment convention explicit without changing the ground truth.

- `scripts/export_prompts.py` writes version 1.1 by default. Use `--version 1.0` for the paper's prompts.
- `scripts/score.py` records the prompt version with `--prompt-version`.
- Added contributor steps and a results template to CONTRIBUTING.md, and an issue form for claiming a run.

## 1.0.0

- First public release: 100 cases, version 1.0 prompts, ground truth, reference engine, parser, scorer, and tests.
