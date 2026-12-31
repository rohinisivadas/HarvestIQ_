"""Farmer codes: replace identifying data with a stable code (BRD R11, A.4).

Rules (see docs/decision_log.md):
  * Only purchase rows have farmers. Sale rows have no farmer code.
  * Codes are F001, F002, ... assigned to the client's PARTY_CODEs in sorted
    order, so every rebuild gives identical codes.
  * A purchase row with no PARTY_CODE but a mobile number that belongs to
    exactly one PARTY_CODE gets that farmer's code (source 'mobile_match').
  * A purchase row that still cannot be identified gets UNIDENTIFIED.
  * Names, mobile numbers and villages are never written to outputs.
"""
from __future__ import annotations

import re

PURCHASE_TYPES = {"purchase", "pur", "buy"}
SALE_TYPES = {"sale"}
DISPATCH_TYPES = {"dispatch"}   # stock movement, not a second sale (design v1.4, D17)
UNIDENTIFIED = "F-UNKNOWN"

SRC_CLIENT = "client_code"
SRC_MOBILE = "mobile_match"
SRC_NONE = "unidentified"


def classify_type(raw: str | None) -> str:
    t = (raw or "").strip().lower()
    if t in PURCHASE_TYPES:
        return "purchase"
    if t in SALE_TYPES:
        return "sale"
    if t in DISPATCH_TYPES:
        return "dispatch"
    return "unknown"


def clean_client_code(raw: str | None) -> str:
    return (raw or "").strip().upper()


def clean_mobile(raw: str | None) -> str:
    """Digits only; returns '' unless it is a 10-digit number."""
    digits = re.sub(r"\D", "", raw or "")
    return digits if len(digits) == 10 else ""


def _sort_key(code: str):
    return (len(code), code)


def build_code_map(client_codes) -> dict[str, str]:
    """client PARTY_CODE -> F001-style code, in sorted order."""
    distinct = sorted({c for c in client_codes if c}, key=_sort_key)
    width = max(3, len(str(len(distinct))))
    return {c: f"F{i:0{width}d}" for i, c in enumerate(distinct, start=1)}


def build_mobile_index(rows) -> dict[str, str]:
    """mobile -> client code, only where a mobile belongs to exactly one code."""
    seen: dict[str, set[str]] = {}
    for r in rows:
        code, mob = clean_client_code(r["party_code"]), clean_mobile(r["mobile"])
        if code and mob:
            seen.setdefault(mob, set()).add(code)
    return {m: next(iter(cs)) for m, cs in seen.items() if len(cs) == 1}


def assign_farmer_codes(rows) -> tuple[list[tuple[str | None, str]], dict[str, str]]:
    """rows: dicts with keys type, party_code, mobile.

    Returns ([(farmer_code or None, source)] in row order, client->F code map).
    """
    rows = list(rows)
    purchases = [r for r in rows if classify_type(r["type"]) == "purchase"]
    code_map = build_code_map(clean_client_code(r["party_code"]) for r in purchases)
    mobile_index = build_mobile_index(purchases)

    out: list[tuple[str | None, str]] = []
    for r in rows:
        if classify_type(r["type"]) != "purchase":
            out.append((None, "not_a_purchase"))
            continue
        code = clean_client_code(r["party_code"])
        if code:
            out.append((code_map[code], SRC_CLIENT))
            continue
        via_mobile = mobile_index.get(clean_mobile(r["mobile"]))
        if via_mobile:
            out.append((code_map[via_mobile], SRC_MOBILE))
        else:
            out.append((UNIDENTIFIED, SRC_NONE))
    return out, code_map
