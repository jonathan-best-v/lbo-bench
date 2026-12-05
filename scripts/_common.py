"""Shared helpers for the command-line scripts."""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

DATA_DIR = os.path.join(ROOT, "data")
WORKBOOK = os.path.join(DATA_DIR, "LBO-Cases-100.xlsx")
CASES_JSONL = os.path.join(DATA_DIR, "cases.jsonl")
PROMPT_FILES = {
    "1.0": CASES_JSONL,
    "1.1": os.path.join(DATA_DIR, "prompts-v1.1.jsonl"),
}
CURRENT_PROMPT_VERSION = "1.1"


def load_cases(path: str = CASES_JSONL):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_prompts(version: str = CURRENT_PROMPT_VERSION) -> dict:
    """Return {case_id: prompt} for one prompt version."""
    if version not in PROMPT_FILES:
        raise SystemExit(f"Unknown prompt version {version}. Choose from {sorted(PROMPT_FILES)}.")
    return {r["case_id"]: r["prompt"] for r in load_cases(PROMPT_FILES[version])}
