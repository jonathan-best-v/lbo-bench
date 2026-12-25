# LBO-Bench

[![tests](https://github.com/jonathan-best-v/lbo-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/jonathan-best-v/lbo-bench/actions/workflows/tests.yml)

An open benchmark that tests whether a large language model can solve a complete leveraged buyout (LBO) model from a text prompt.

Each of the 100 cases gives the model a full set of deal inputs and asks for eleven linked outputs, from purchase enterprise value through investor IRR. Every answer is checked against a deterministic ground truth. A case counts as correct only when all eleven outputs are correct.

This repository holds the case set, the exact prompts, the ground truth, a reference Python engine that reproduces the ground truth, and a parser and scorer so the benchmark can be run on any model.

It accompanies the paper:

> Jonathan Vidal. *Analysis of Frontier Large Language Models (LLMs) in Financial Leveraged Buyout (LBO) Modeling.* 2026. [Paper link](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7273418)

## Why this exists

Most public finance benchmarks for LLMs test question answering over documents or spreadsheet manipulation. An LBO is different. Its outputs form a dependency chain: the debt schedule depends on cash flow, taxes, and interest, exit equity depends on the debt schedule, and returns depend on exit equity. A response can look reasonable and still carry one wrong link through every later number. This benchmark isolates that task in a fixed, text-only design with a transparent answer key.

## Published results

Full-case accuracy from the paper, one trial per model per case, 300 observations in total.

| Model | Correct | Accuracy |
| --- | ---: | ---: |
| ChatGPT | 63 of 100 | 63% |
| Claude | 58 of 100 | 58% |
| Gemini | 42 of 100 | 42% |

All three models were near perfect on the opening calculations and much weaker once debt repayment had to be linked to exit equity and returns. The full tables are in [results/published-results.md](results/published-results.md).

## Results wanted

New runs on other models are welcome. See the [call for results](https://github.com/jonathan-best-v/lbo-bench/issues/1) to claim a model, and [CONTRIBUTING.md](CONTRIBUTING.md) for the steps.

## The case set

| Tier | Cases | Debt structure | Repayment | Operating build |
| --- | ---: | --- | --- | --- |
| 1, Simple | 40 | One tranche | None | Flat EBITDA and revenue |
| 2, Intermediate | 35 | One tranche | Mandatory amortization | Full free cash flow build |
| 3, Complex | 25 | Two tranches | Mandatory amortization plus cash sweep | Full free cash flow build, fees, different exit multiple |

- 100 synthetic cases, generated with random seed 4902960.
- 10 adverse cases with poor outcomes for the sponsor, including 3 where exit equity is zero.
- Holding periods of 3, 5, or 7 years.
- Every prompt uses the same fixed wording: 279 words in version 1.0 and 329 words in version 1.1. No few-shot examples, no chain-of-thought request, no role instructions.

The eleven required outputs, in dependency order:

1. Purchase enterprise value
2. Initial debt at close
3. Initial sponsor equity contribution
4. EBITDA by year
5. Unlevered free cash flow by year
6. Cash available for debt repayment by year
7. Debt balance at exit
8. Exit enterprise value
9. Exit equity value
10. Investor IRR
11. Money-on-money multiple

## Quick start

Python 3. Tested on 3.12 and the current release. The parser, scorer, engine, and tests use only the standard library.

```bash
git clone https://github.com/jonathan-best-v/lbo-bench.git
cd lbo-bench

python -m unittest discover -s tests -t .     # 45 tests
python scripts/verify_ground_truth.py          # engine vs stored answers
```

Expected output of the verification:

```
VERIFIED. 100 cases, 2246 comparisons, 0 mismatches, relative tolerance 1e-08
```

## Run the benchmark on a model

1. Get the prompts. To write them out as one text file per case:

   ```bash
   python scripts/export_prompts.py prompts_out/
   ```

   This writes version 1.1, the current prompt set. Add `--version 1.0` for the set used in the paper.

2. Send each prompt to the model in a fresh conversation. One case per conversation. Do not ask the model to explain, reconsider, or repair an answer. The first complete response is final.

3. Save the responses in either format:

   - a JSONL file with one object per line: `{"case_id": "LBO-001", "response": "..."}`
   - a directory of text files named by case ID, such as `LBO-001.txt`

4. Score them:

   ```bash
   python scripts/score.py responses.jsonl --name my-model --out results/my-model
   ```

   Add `--prompt-version 1.0` if the responses came from the version 1.0 prompts. The version is recorded in the summary.

   This prints full-case accuracy, accuracy by tier, adverse-case accuracy, line-item accuracy, and the primary error origin distribution. It also writes a per-case CSV and a summary JSON.

To check sensitivity to the currency tolerance, pass `--currency-tol`, for example `--currency-tol 0.01` for 1%.

## Scoring rules

| Output type | Rule |
| --- | --- |
| Currency values | Within 0.1% relative error |
| Investor IRR | Within 10 basis points, absolute |
| Money-on-money multiple | Within 0.01x, absolute |
| By-year outputs | Length equals the holding period and every element is within the currency tolerance |

- **Full-case accuracy** is the headline metric. All eleven outputs must be correct.
- **Primary error origin** is the earliest incorrect output in dependency order. This keeps one early mistake from being counted as several separate errors.
- A missing label, a range, a refusal, or a line with no recoverable number is scored incorrect. The parser never reads a missing value as zero and never picks a number out of a range.
- When the ground truth for a currency value is exactly zero, relative error is undefined, so the scorer accepts an absolute error of up to 0.01 ($mm).

## Modeling conventions

Every prompt states these conventions, and the ground truth follows them:

- Revenue grows at the same annual rate as EBITDA.
- Interest is calculated on beginning-of-year debt.
- Unlevered taxes are based on positive EBIT. Levered taxes are based on positive EBIT less interest.
- Mandatory amortization is paid before the cash sweep. Sweep payments are applied to Tranche A before Tranche B.
- No minimum cash is held. Exit equity is floored at zero. There are no interim sponsor distributions.

The ground truth also uses these standard definitions, which the prompt does not spell out:

- Sponsor equity equals purchase enterprise value plus transaction and financing fees, less initial debt.
- With no interim distributions, IRR equals MOIC to the power of one over the holding period, minus one. When exit equity is zero, IRR is negative 100%.

For a $100m acquisition with $3m in transaction and financing fees and $60m in new debt, total uses are $100m + $3m = $103m. Sponsor equity is $103m − $60m = $43m, so total sources are $60m + $43m = $103m. With fees removed and debt held at $60m, uses fall to $100m and sponsor equity falls to $100m − $60m = $40m, bringing total sources to $60m + $40m = $100m.

### Working-capital sign convention

The reference engine (`lbo_bench/engine.py`) subtracts the change in net working capital (`d_nwc`) when calculating unlevered free cash flow and cash available for debt repayment. A positive change is a build that consumes cash; a negative change is a release that generates cash.

For example, assume EBITDA of $20m, unlevered cash taxes of $4m, and capital expenditures of $5m. All amounts below are in $mm.

| Scenario | EBITDA | Cash taxes | Capex | Change in NWC | Unlevered free cash flow |
| --- | ---: | ---: | ---: | ---: | ---: |
| Working-capital build | 20 | 4 | 5 | +2 | 20 - 4 - 5 - 2 = 9 |
| Working-capital release | 20 | 4 | 5 | -2 | 20 - 4 - 5 - (-2) = 13 |

The release produces $4m more free cash flow than the build ($13m - $9m = $4m). The same working-capital sign convention applies when calculating cash available for debt repayment, before accounting for interest, levered taxes, and the zero floor.

## Prompt versions

The ground truth is identical for both versions. Only the prompt text differs.

- **Version 1.0** is the prompt set used in the paper. It leaves two conventions implicit that the ground truth applies: cash available for debt repayment is floored at zero, and mandatory amortization is limited by the cash available that year. These change the answer in 14 of the 100 cases: LBO-043, 044, 047, 058, 059, 060, 066, 069, 072, 078, 085, 093, 098, and 099. A model that pays full mandatory amortization regardless of cash is marked wrong on those cases from the cash available line onward.
- **Version 1.1** adds three sentences that state these conventions and define cash available for debt repayment. Nothing else changes. Use version 1.1 for new results.

The added text, inserted after "There are no interim sponsor distributions.":

> Cash available for debt repayment equals EBITDA less capital expenditures, the change in net working capital, levered taxes, and interest, floored at zero. Mandatory amortization is limited by the cash available that year and is paid on Tranche A before Tranche B. Any unpaid amortization remains in the debt balance.

Results from the two versions should be reported separately. Version 1.0 results are comparable to the paper.

## Repository layout

| Path | Contents |
| --- | --- |
| `data/LBO-Cases-100.xlsx` | The original case workbook: design summary, case inputs, exact prompts, ground truth, descriptive statistics |
| `data/cases.jsonl` | The same cases in machine-readable form, one record per case, with the version 1.0 prompts |
| `data/prompts-v1.1.jsonl` | The version 1.1 prompts |
| `lbo_bench/engine.py` | Reference LBO engine that reproduces the ground truth |
| `lbo_bench/parser.py` | Extracts the eleven outputs from raw response text |
| `lbo_bench/scoring.py` | Tolerances, full-case scoring, primary error origin, summaries |
| `scripts/verify_ground_truth.py` | Recomputes all 2,246 ground truth values and compares them |
| `scripts/score.py` | Scores a set of model responses |
| `scripts/export_prompts.py` | Writes one prompt file per case |
| `scripts/build_prompts.py` | Builds the version 1.1 prompts from version 1.0 |
| `scripts/build_dataset.py` | Rebuilds `cases.jsonl` from the workbook (needs `openpyxl`) |
| `tests/` | 45 unit tests for the engine, parser, scorer, and prompt versions |
| `results/published-results.md` | Result tables from the paper |

## Scope and limitations

- The cases are synthetic, not live transactions. This allows a verified answer key and avoids confidentiality problems.
- The operating model is compact. It does not include purchase accounting, revolvers, minimum cash, add-on acquisitions, management rollover, dividend recapitalizations, or covenant testing.
- The published results used the version 1.0 prompts and one response per model per case through each provider's web interface, so they do not measure variation across repeated attempts and reflect one collection window.
- The raw model responses from the paper's collection are not included in this release.
- The engine in this repository is a reference implementation that reconciles exactly with the published ground truth. The parser and scorer implement the rules described in the paper.
- The benchmark tests text answers, not agents that build spreadsheets or run code.

## Contributing

Results for new models, parser edge cases, and proposals for harder case tiers are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Citation

```bibtex
@article{vidal2026lbo,
  title  = {Analysis of Frontier Large Language Models (LLMs) in Financial Leveraged Buyout (LBO) Modeling},
  author = {Vidal, Jonathan},
  year   = {2026}
}
```

## License

MIT. See [LICENSE](LICENSE).
