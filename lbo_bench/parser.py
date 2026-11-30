"""Response parser.

Extracts the eleven labeled outputs from a model's raw response text.

Rules
-----
* A missing label is reported as missing. It is never read as zero.
* A range ("120 to 130", "between 120 and 130") is not a point estimate and is
  reported as a range. No number is selected from it.
* A refusal or a line with no recoverable number is reported as such.
* Cosmetic variation does not change the value: currency symbols, thousands
  separators, percent signs, a trailing "x", markdown emphasis, and
  parenthetical (accounting) negatives are all accepted.
* By-year lines accept comma- or semicolon-separated values.
* An IRR written without a percent sign and with absolute value at or below 1
  is read as a decimal rate (0.152 means 15.2%). Any other IRR is read as a
  percentage.
* When a label appears more than once, the last occurrence is used.

Every extraction has one of these statuses:
    ok, missing, range, refusal, unparseable
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Union

Value = Union[float, List[float], None]

# (category key, canonical label, kind)
LABELS = [
    ("purchase_ev", "Purchase Enterprise Value", "currency"),
    ("initial_debt", "Initial Debt at Close", "currency"),
    ("sponsor_equity", "Initial Sponsor Equity Contribution", "currency"),
    ("ebitda_by_year", "EBITDA by Year", "vector"),
    ("ufcf_by_year", "Unlevered Free Cash Flow by Year", "vector"),
    ("cash_available_by_year", "Cash Available for Debt Repayment by Year", "vector"),
    ("debt_at_exit", "Debt Balance at Exit", "currency"),
    ("exit_ev", "Exit Enterprise Value", "currency"),
    ("exit_equity", "Exit Equity Value", "currency"),
    ("irr", "Investor IRR", "irr"),
    ("moic", "Money-on-Money Multiple", "multiple"),
]

_REFUSAL_WORDS = (
    "n/a", "cannot", "can't", "unable", "insufficient", "not enough",
    "undefined", "unknown", "not applicable", "not determinable",
    "indeterminate", "not calculable",
)
_RANGE_RE = re.compile(
    r"\d\s*(?:to|through|[–—]|-(?=\s*\$?\s*\d))\s*\$?\s*\d|\bbetween\b",
    re.IGNORECASE,
)
_NUMBER_RE = re.compile(
    r"\(?\s*[-+−]?\s*\$?\s*(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?\s*\)?"
    r"|\(?\s*[-+−]?\s*\$?\s*\.\d+\s*\)?"
)


@dataclass
class Extraction:
    value: Value
    status: str                 # ok | missing | range | refusal | unparseable
    raw: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def _strip_markup(text: str) -> str:
    return text.replace("**", "").replace("__", "").replace("`", "").replace("|", " ")


def _to_float(token: str) -> Optional[float]:
    t = token.strip()
    negative = t.startswith("(") and t.endswith(")")
    t = t.strip("()").replace("$", "").replace(",", "").replace(" ", "")
    t = t.replace("−", "-")
    if not t or t in "+-":
        return None
    try:
        v = float(t)
    except ValueError:
        return None
    return -abs(v) if negative else v


def _numbers(fragment: str) -> List[float]:
    out = []
    for m in _NUMBER_RE.finditer(fragment):
        v = _to_float(m.group(0))
        if v is not None:
            out.append(v)
    return out


def _parse_scalar(fragment: str, kind: str) -> Extraction:
    raw = fragment
    s = _strip_markup(fragment).strip().rstrip(".;,")
    if not s:
        return Extraction(None, "unparseable", raw)
    low = s.lower()
    if any(w in low for w in _REFUSAL_WORDS):
        return Extraction(None, "refusal", raw)
    if _RANGE_RE.search(s):
        return Extraction(None, "range", raw)
    nums = _numbers(s)
    if len(nums) != 1:
        return Extraction(None, "unparseable", raw)
    v = nums[0]
    if kind == "irr":
        if "%" in s or abs(v) > 1.0:
            v = v / 100.0
    return Extraction(v, "ok", raw)


def _split_vector(s: str, expected_len: Optional[int]) -> Optional[List[float]]:
    candidates = []
    if ";" in s:
        candidates.append(s.split(";"))
    candidates.append(re.split(r",\s+", s))
    candidates.append(s.split(","))
    candidates.append(s.split())
    parsed = []
    for parts in candidates:
        vals = []
        for part in parts:
            nums = _numbers(part)
            if len(nums) != 1:
                vals = None
                break
            vals.append(nums[0])
        if vals:
            parsed.append(vals)
    if not parsed:
        return None
    if expected_len is not None:
        for vals in parsed:
            if len(vals) == expected_len:
                return vals
    return parsed[0]


def _parse_vector(fragment: str, expected_len: Optional[int]) -> Extraction:
    raw = fragment
    s = _strip_markup(fragment).strip().rstrip(".;,")
    s = s.strip("[]")
    if not s:
        return Extraction(None, "unparseable", raw)
    low = s.lower()
    if any(w in low for w in _REFUSAL_WORDS):
        return Extraction(None, "refusal", raw)
    if _RANGE_RE.search(s):
        return Extraction(None, "range", raw)
    # Drop "Year 1:" or "Y1 =" style prefixes inside the line.
    s = re.sub(r"(?i)\b(?:year|yr|y)\s*\d+\s*[:=]\s*", "", s)
    vals = _split_vector(s, expected_len)
    if vals is None:
        return Extraction(None, "unparseable", raw)
    return Extraction(vals, "ok", raw)


def _find_fragment(text: str, label: str) -> Optional[str]:
    # The label may carry a unit suffix such as "($mm)", "(%)" or "(x)".
    pat = re.compile(
        r"(?im)^[^\S\n]*[#>*\-\d.)\s]*"
        + r"\s+".join(re.escape(w) for w in label.split())
        + r"\s*(?:\([^)\n]*\))?\s*[:=][^\S\n]*(.*)$"
    )
    matches = list(pat.finditer(_strip_markup(text)))
    if not matches:
        return None
    return matches[-1].group(1)


def parse_response(text: Optional[str], holding_period: Optional[int] = None) -> Dict[str, Extraction]:
    """Parse one response into an Extraction per output category."""
    text = text or ""
    out: Dict[str, Extraction] = {}
    for key, label, kind in LABELS:
        frag = _find_fragment(text, label)
        if frag is None:
            out[key] = Extraction(None, "missing")
        elif kind == "vector":
            out[key] = _parse_vector(frag, holding_period)
        else:
            out[key] = _parse_scalar(frag, kind)
    return out
