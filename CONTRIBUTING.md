# Contributing

Contributions are welcome. The most useful ones:

1. **Results for a new model.** Run the 100 prompts as described in the README, score them with `scripts/score.py`, and open a pull request that adds the summary JSON and per-case CSV under `results/`. Include the model name, the version or mode shown at collection time, the collection dates, and whether an API or a web interface was used.
2. **Parser edge cases.** If a model's formatting is misread, open an issue with the raw response line. A pull request should add a test to `tests/test_parser.py`.
3. **New case tiers.** Proposals for harder structures, such as revolvers, PIK interest, or minimum cash, should come with a written convention list first, so the ground truth is unambiguous.

Ground rules:

- The 100 published cases and their ground truth are fixed. Changes to them need a new version of the case set, not an edit.
- Run `python -m unittest discover -s tests -t .` and `python scripts/verify_ground_truth.py` before opening a pull request. Both must pass.
- One response per case, first complete answer final. Do not submit results from repaired or repeated attempts unless the submission says so clearly.
