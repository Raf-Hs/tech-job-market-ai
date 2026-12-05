"""Text normalization, job-title classification, country mapping and salary parsing.

These functions are used by the Python ingestion layer. The same taxonomies
are applied in SQL/dbt so that every posting can be traced back to a seed row.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache

from tech_jobs.config import load_seed

TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
WS_RE = re.compile(r"[ \t\r\f\v]+")
MULTI_NL_RE = re.compile(r"\n{3,}")
DASH_RE = re.compile(r"[\u2010-\u2015\u2212]")
CURRENCY_TOKENS = {
    "USD": "USD",
    "US$": "USD",
    "$": "USD",
    "EUR": "EUR",
    "€": "EUR",
    "GBP": "GBP",
    "£": "GBP",
    "MXN": "MXN",
    "MX$": "MXN",
    "CAD": "CAD",
    "C$": "CAD",
    "INR": "INR",
    "₹": "INR",
}


def strip_html(value: str | None, preserve_newlines: bool = True) -> str:
    if not value:
        return ""
    text = SCRIPT_RE.sub(" ", value)
    text = re.sub(r"<\s*br\s*/?\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</\s*(p|div|li|tr|h[1-6])\s*>", "\n", text, flags=re.IGNORECASE)
    text = TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = DASH_RE.sub("-", text).replace("\xa0", " ")
    text = WS_RE.sub(" ", text)
    if preserve_newlines:
        text = re.sub(r" *\n *", "\n", text)
        text = MULTI_NL_RE.sub("\n\n", text)
    else:
        text = re.sub(r"\s+", " ", text)
    return text.strip()


def first_meaningful_line(text: str, max_len: int = 400) -> str:
    for line in text.splitlines():
        line = line.strip(" \t-|")
        if len(line) >= 3:
            return line[:max_len]
    return text.strip()[:max_len]


@lru_cache(maxsize=4)
def _role_rules() -> tuple[dict, ...]:
    rows = []
    for r in load_seed("role_title_rules.csv"):
        rows.append(
            {
                "priority": int(r["priority"]),
                "role_id": r["role_id"],
                "pattern": r["pattern"],
                "regex": re.compile(r["pattern"], re.IGNORECASE),
                "notes": r.get("notes", ""),
            }
        )
    return tuple(sorted(rows, key=lambda x: x["priority"]))


def classify_role(title: str) -> str:
    return classify_role_traced(title)[0]


def classify_role_traced(title: str) -> tuple[str, int | None, str | None]:
    text = (title or "").lower()
    if not text.strip():
        return "non_tech", None, None
    for rule in _role_rules():
        if rule["regex"].search(text):
            return rule["role_id"], rule["priority"], rule["pattern"]
    return "non_tech", None, None


@lru_cache(maxsize=4)
def _country_rules() -> tuple[dict, ...]:
    rows = []
    for r in load_seed("country_location_rules.csv"):
        rows.append(
            {
                "priority": int(r["priority"]),
                "country_code": r["country_code"],
                "pattern": r["pattern"],
                "regex": re.compile(r["pattern"], re.IGNORECASE),
            }
        )
    return tuple(sorted(rows, key=lambda x: x["priority"]))


def normalize_country(location: str | None) -> str:
    if not location:
        return "XX"
    text = str(location).lower()
    for rule in _country_rules():
        if rule["regex"].search(text):
            return rule["country_code"]
    return "XX"


@lru_cache(maxsize=4)
def _skill_taxonomy() -> tuple[dict, ...]:
    rows = []
    for r in load_seed("skills.csv"):
        rows.append(
            {
                "skill_id": r["skill_id"],
                "skill_name": r["skill_name"],
                "category": r["category"],
                "pattern": r["aliases_regex"],
                "regex": re.compile(r["aliases_regex"], re.IGNORECASE),
                "is_ai_related": r["is_ai_related"].lower() == "true",
                "is_legacy": r["is_legacy"].lower() == "true",
                "analysis_group": r["analysis_group"],
            }
        )
    return tuple(rows)


def extract_skills(text: str | None) -> list[str]:
    if not text:
        return []
    lowered = text.lower()
    return [s["skill_id"] for s in _skill_taxonomy() if s["regex"].search(lowered)]


def skill_taxonomy() -> tuple[dict, ...]:
    return _skill_taxonomy()


def role_taxonomy_ids() -> set[str]:
    return {r["role_id"] for r in _role_rules()} | {"non_tech"}


def validate_taxonomies() -> list[str]:
    """Return a list of validation errors; empty means all seeds are usable."""
    errors: list[str] = []
    for rule in _role_rules():
        if not rule["pattern"].strip():
            errors.append(f"Empty role pattern for {rule['role_id']}")
    for skill in _skill_taxonomy():
        if not skill["pattern"].strip():
            errors.append(f"Empty skill pattern for {skill['skill_id']}")
    role_ids = [r["role_id"] for r in _role_rules()]
    if len(role_ids) != len(set(role_ids)):
        errors.append("Duplicate role_id in role title rules")
    return errors


# ---------------------------------------------------------------------------
# Salary parsing
# ---------------------------------------------------------------------------

_AMOUNT = r"([0-9][0-9\.,]*)\s*([kKmM])?"
_RANGE_RE = re.compile(
    rf"(?:[$€£₹]|USD|EUR|GBP|MXN|CAD|INR|US\$|MX\$|C\$)?\s*{_AMOUNT}"
    rf"\s*(?:-|to|through)\s*"
    rf"(?:[$€£₹]|USD|EUR|GBP|MXN|CAD|INR|US\$|MX\$|C\$)?\s*{_AMOUNT}",
    re.IGNORECASE,
)
_SINGLE_RE = re.compile(
    rf"(?:[$€£₹]|USD|EUR|GBP|MXN|CAD|INR|US\$|MX\$|C\$)\s*{_AMOUNT}",
    re.IGNORECASE,
)
_K_RE = re.compile(rf"\b{_AMOUNT}\b", re.IGNORECASE)
_PERIOD_PATTERNS = [
    ("hourly", re.compile(r"per\s+hour|hourly|/\s*(hr|hour)\b|an\s+hour", re.I)),
    ("daily", re.compile(r"per\s+day|daily|/\s*day\b", re.I)),
    ("weekly", re.compile(r"per\s+week|weekly|/\s*(wk|week)\b", re.I)),
    ("biweekly", re.compile(r"bi-?weekly|every\s+two\s+weeks", re.I)),
    ("monthly", re.compile(r"per\s+month|monthly|/\s*(mo|month)\b", re.I)),
    ("annual", re.compile(r"per\s+(year|annum)|annual|yearly|/\s*(yr|year)\b", re.I)),
]
_BAD_CONTEXT_RE = re.compile(r"401\s*k|403\s*b|529|equity|options|bonus\s+percentage", re.I)
_PERIOD_MULTIPLIER = {
    "hourly": 2080.0,
    "daily": 260.0,
    "weekly": 52.0,
    "biweekly": 26.0,
    "monthly": 12.0,
    "annual": 1.0,
}


@dataclass
class SalaryParse:
    raw_text: str
    currency: str | None
    period: str | None
    period_assumed: bool
    min_value: float | None
    max_value: float | None
    annual_min: float | None
    annual_max: float | None
    confidence: str  # explicit | high | medium | low
    notes: str = ""


def _normalize_number(token: str) -> float:
    token = token.strip().replace(" ", "")
    if not token:
        return 0.0
    if "," in token and "." in token:
        if token.rfind(",") > token.rfind("."):
            token = token.replace(".", "").replace(",", ".")
        else:
            token = token.replace(",", "")
    elif "," in token:
        parts = token.split(",")
        if len(parts) > 1 and all(len(p) == 3 for p in parts[1:]):
            token = "".join(parts)
        else:
            token = token.replace(",", ".")
    elif "." in token:
        parts = token.split(".")
        if len(parts) > 1 and all(len(p) == 3 for p in parts[1:]):
            token = "".join(parts)
    try:
        return float(token)
    except ValueError:
        return 0.0


def _detect_currency(text: str) -> str | None:
    upper = text.upper()
    for token in ("MXN", "MX$", "CAD", "C$", "USD", "US$", "EUR", "GBP", "INR"):
        if token in upper:
            return CURRENCY_TOKENS[token]
    for sym, code in (("₹", "INR"), ("€", "EUR"), ("£", "GBP"), ("$", "USD")):
        if sym in text:
            return code
    return None


def _detect_period(text: str) -> str | None:
    for period, regex in _PERIOD_PATTERNS:
        if regex.search(text):
            return period
    return None


def _assume_period(value: float, currency: str) -> str:
    if currency in {"MXN", "INR"}:
        return "monthly" if value < 1_000_000 else "annual"
    return "hourly" if value < 1_000 else "annual"


def parse_salary(text: str | None, default_currency: str = "USD") -> SalaryParse | None:
    """Parse the first explicit salary range or amount in free text.

    This is deliberately conservative: a bare number without a currency symbol,
    currency code or ``k`` suffix is not treated as salary. Every assumption is
    returned in the result so downstream models can label confidence.
    """
    if not text:
        return None
    clean = strip_html(text, preserve_newlines=False)
    if not clean or _BAD_CONTEXT_RE.search(clean):
        return None
    currency = _detect_currency(clean) or default_currency
    period = _detect_period(clean)
    match = _RANGE_RE.search(clean)
    min_raw = max_raw = None
    if match:
        min_raw = _normalize_number(match.group(1)) * (1000 if (match.group(2) or "").lower() == "k" else 1)
        max_raw = _normalize_number(match.group(3)) * (1000 if (match.group(4) or "").lower() == "k" else 1)
        confidence = "explicit" if (currency or period) else "medium"
    else:
        match = _SINGLE_RE.search(clean)
        if not match:
            match = _K_RE.search(clean)
            if not match:
                return None
            # A bare number needs the k suffix; otherwise it is too ambiguous.
            if (match.group(2) or "").lower() != "k":
                return None
            confidence = "medium"
        else:
            confidence = "explicit"
        min_raw = _normalize_number(match.group(1)) * (1000 if (match.group(2) or "").lower() == "k" else 1)
        max_raw = min_raw
        if match.group(2):
            confidence = "high"
    if not min_raw or not max_raw:
        return None
    if min_raw > max_raw:
        min_raw, max_raw = max_raw, min_raw
    if min_raw < 10 or max_raw > 5_000_000:
        return None
    assumed = False
    if not period:
        period = _assume_period(min_raw, currency)
        assumed = True
    multiplier = _PERIOD_MULTIPLIER[period]
    annual_min = round(min_raw * multiplier, 2)
    annual_max = round(max_raw * multiplier, 2)
    if annual_min > 2_000_000 or annual_max > 5_000_000:
        return None
    return SalaryParse(
        raw_text=match.group(0).strip(),
        currency=currency,
        period=period,
        period_assumed=assumed,
        min_value=min_raw,
        max_value=max_raw,
        annual_min=annual_min,
        annual_max=annual_max,
        confidence=confidence,
        notes="period assumed from currency and magnitude" if assumed else "",
    )


def normalize_location(location: str | None) -> str:
    if not location:
        return ""
    return re.sub(r"\s+", " ", str(location)).strip()


def is_remote(location: str | None, title: str | None = None) -> bool:
    text = f"{location or ''} {title or ''}".lower()
    return bool(re.search(r"\bremote\b|anywhere|distributed|work from home|wfh", text))


def dedupe_text(text: str | None) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip().lower()


def batch_extract_skills(texts: Iterable[str]) -> list[list[str]]:
    return [extract_skills(t) for t in texts]


def role_ids_for(titles: Sequence[str]) -> list[str]:
    return [classify_role(t) for t in titles]
