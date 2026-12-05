# Contributing

The most useful contribution is a benchmark run on a model that has not been tested yet. Claim one in the [call for results](https://github.com/jonathan-best-v/lbo-bench/issues/1) first, so two people do not run the same model.

## Contribute a benchmark run

**What you need**

- Your own GitHub account
- Python 3 and git
- Access to the model you claimed, through its website or an API key
- About one to three hours. An API is faster than a website.

**Steps**

1. Fork this repository and clone your fork.
2. Check the setup. Both commands must pass.

   ```bash
   python -m unittest discover -s tests -t .
   python scripts/verify_ground_truth.py
   ```

3. Export the version 1.1 prompts:

   ```bash
   python scripts/export_prompts.py prompts_out/
   ```

4. Send each of the 100 prompts to the model, one case per new conversation, exactly as written.
5. Save each reply exactly as returned, as `responses/LBO-001.txt` through `responses/LBO-100.txt`.
6. Score the run. Use a short name such as `provider-model-setting`.

   ```bash
   python scripts/score.py responses --name <name> --out results/<name>
   ```

7. Add `results/<name>.md` using the template below.
8. Open a pull request that adds the three files under `results/`: `<name>.json`, `<name>.csv`, and `<name>.md`. Do not include the `responses` folder unless you want to share the raw answers.

**Rules**

- The model sees only the prompt text. Do not show it the answer key in `data/`, and do not open those files in the same session that answers the cases.
- Turn off memory, custom instructions, web search, and code tools where the interface allows. If the model ran code or searched anyway, say so in your results file.
- One response per case. The first complete answer is final. Do not ask the model to explain, fix, or redo an answer. Retry only after a technical failure such as a timeout, and list those cases.
- Never write, edit, or guess a response. If a case could not be collected, leave it out and list it. A missing case is scored incorrect.
- Do not change the cases, the ground truth, or the scoring code in a results pull request.
- If an AI assistant helped run the collection, say so in the pull request.

**Results file template**

```markdown
# <Model name>

- Provider:
- Model and version as shown:
- Setting (for example, reasoning level):
- Interface: website or API
- Prompt version: 1.1
- Collection dates:
- Memory, search, and code tools: off, or describe what was on
- Cases retried after a technical failure:
- Cases not collected:
- Full-case accuracy: __ of 100
```

## Other contributions

- **Parser edge cases.** If a model's formatting is misread, open an issue with the raw response line. A pull request should add a test to `tests/test_parser.py`.
- **New case tiers.** Proposals for harder structures, such as revolvers, PIK interest, or minimum cash, should come with a written convention list first, so the ground truth is unambiguous.

## Ground rules

- The 100 published cases and their ground truth are fixed. Changes to them need a new version of the case set, not an edit.
- Prompt changes need a new prompt version. Version 1.0 and 1.1 results are reported separately.
- Run `python -m unittest discover -s tests -t .` and `python scripts/verify_ground_truth.py` before opening a pull request. Both must pass.
