"""Quantity units: one rule, one place.

HarvestIQ measures every quantity in KILOGRAMS (BRD R5). This module holds the
only conversion table in the project. Anything that needs kg imports from here.

Factors:
    kg      -> 1       (BRD R5)
    crate   -> 15      (BRD business rule 1)
    qtl     -> 100     (a quintal is 100 kg; BRD abbreviations)
    tonne   -> 1000    (Agmarknet arrivals are in Metric Tonnes)

Note: "MT" is deliberately NOT an alias for tonne. In the BRD, MT means
modern trade (supermarket chains).
"""
from __future__ import annotations

import math

CLEAN_UNIT = "kg"

# canonical unit -> kg per unit
UNIT_TO_KG: dict[str, float] = {
    "kg": 1.0,
    "crate": 15.0,
    "qtl": 100.0,
    "tonne": 1000.0,
}

# spelling found in data (lower case, trimmed) -> canonical unit
UNIT_ALIASES: dict[str, str] = {
    "kg": "kg",
    "kgs": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "crate": "crate",
    "crates": "crate",
    "qtl": "qtl",
    "quintal": "qtl",
    "quintals": "qtl",
    "tonne": "tonne",
    "tonnes": "tonne",
    "metric tonne": "tonne",
    "metric tonnes": "tonne",
}


class UnitError(ValueError):
    """Raised when a unit or quantity cannot be converted. Stops the run."""


def normalise_unit(raw: str | None) -> str:
    key = (raw or "").strip().lower()
    if key not in UNIT_ALIASES:
        raise UnitError(f"Unknown unit {raw!r}. Known units: {sorted(UNIT_ALIASES)}")
    return UNIT_ALIASES[key]


def parse_qty(raw: str | float | int | None) -> float:
    """Parse a quantity. Accepts thousands commas (Agmarknet: '1,125.00')."""
    if isinstance(raw, (int, float)):
        value = float(raw)
    else:
        text = (raw or "").strip().replace(",", "")
        if text == "":
            raise UnitError("Quantity is empty")
        try:
            value = float(text)
        except ValueError:
            raise UnitError(f"Quantity {raw!r} is not a number") from None
    if not math.isfinite(value):
        raise UnitError(f"Quantity {raw!r} is not a finite number")
    return value


def to_kg(qty: str | float | int | None, unit: str | None) -> float:
    """Convert a quantity in `unit` to kilograms."""
    return parse_qty(qty) * UNIT_TO_KG[normalise_unit(unit)]
