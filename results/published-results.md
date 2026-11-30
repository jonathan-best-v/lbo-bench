# Published results

These tables reproduce the results reported in the paper. Each model received every case once, in a fresh conversation, through its official web interface. 300 observations in total.

Models as recorded at collection time:

- ChatGPT: the default model shown in the interface, with High reasoning.
- Claude: Sonnet 5, Medium.
- Gemini: Pro Extended at the start. The interface later changed mode, and the final observations were completed on Flash-Lite Extended.

## Full-case accuracy

| Model | Trials | Correct | Incorrect | Accuracy |
| --- | ---: | ---: | ---: | ---: |
| ChatGPT | 100 | 63 | 37 | 63.0% |
| Claude | 100 | 58 | 42 | 58.0% |
| Gemini | 100 | 42 | 58 | 42.0% |

## Line-item accuracy

| Output | ChatGPT | Claude | Gemini |
| --- | ---: | ---: | ---: |
| Purchase EV | 100.0% | 100.0% | 99.0% |
| Initial debt | 100.0% | 100.0% | 99.0% |
| Sponsor equity | 100.0% | 100.0% | 98.0% |
| EBITDA by year | 100.0% | 100.0% | 97.0% |
| UFCF by year | 100.0% | 100.0% | 92.0% |
| Cash for debt repayment | 84.0% | 85.0% | 78.0% |
| Exit debt | 86.0% | 86.0% | 83.0% |
| Exit EV | 100.0% | 100.0% | 97.0% |
| Exit equity | 69.0% | 62.0% | 52.0% |
| IRR | 69.0% | 62.0% | 49.0% |
| MOIC | 71.0% | 63.0% | 53.0% |

## Full-case accuracy by tier

| Tier | Cases | ChatGPT | Claude | Gemini |
| --- | ---: | ---: | ---: | ---: |
| 1, Simple | 40 | 33 (82.5%) | 25 (62.5%) | 19 (47.5%) |
| 2, Intermediate | 35 | 20 (57.1%) | 15 (42.9%) | 14 (40.0%) |
| 3, Complex | 25 | 10 (40.0%) | 18 (72.0%) | 9 (36.0%) |

## Adverse and non-adverse cases

| Subset | Cases | ChatGPT | Claude | Gemini |
| --- | ---: | ---: | ---: | ---: |
| Adverse | 10 | 3 | 3 | 1 |
| Non-adverse | 90 | 60 | 55 | 41 |

## Primary error origin

The earliest incorrect output in dependency order, counted once per incorrect case.

| Origin | ChatGPT | Claude | Gemini |
| --- | ---: | ---: | ---: |
| Purchase EV | 0 | 0 | 1 |
| Sponsor equity | 0 | 0 | 1 |
| EBITDA by year | 0 | 0 | 2 |
| UFCF by year | 0 | 0 | 5 |
| Cash for debt repayment | 16 | 15 | 14 |
| Exit debt | 1 | 1 | 1 |
| Exit equity | 20 | 26 | 31 |
| IRR | 0 | 0 | 3 |
| Total incorrect | 37 | 42 | 58 |

## Full-case correct counts under alternative currency tolerances

| Currency tolerance | ChatGPT | Claude | Gemini |
| --- | ---: | ---: | ---: |
| 0.01% | 55 | 46 | 25 |
| 0.1% (primary) | 63 | 58 | 42 |
| 1% | 63 | 59 | 46 |
| 5% | 63 | 59 | 46 |

## Cross-model agreement

- All three models correct: 24 cases.
- All three models incorrect: 21 cases.
- Exactly one model correct: 19 cases.
- At least one model incorrect: 76 cases.
