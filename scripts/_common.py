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


def load_cases(path: str = CASES_JSONL):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]
