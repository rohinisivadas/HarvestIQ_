import pytest

from units import CLEAN_UNIT, UNIT_TO_KG, UnitError, normalise_unit, to_kg


def test_clean_unit_is_kilogram():
    assert CLEAN_UNIT == "kg"


@pytest.mark.parametrize("qty,unit,expected", [
    (150, "Kg", 150), (10, "Crates", 150), (1, "Crate", 15),
    (2, "Qtl", 200), (1.5, "quintal", 150), (3, "Metric Tonnes", 3000),
    ("1,125.00", "Metric Tonnes", 1_125_000), ("100", " KG ", 100),
])
def test_to_kg(qty, unit, expected):
    assert to_kg(qty, unit) == pytest.approx(expected)


def test_one_crate_is_15_kg_one_quintal_is_100_kg():
    assert UNIT_TO_KG["crate"] == 15 and UNIT_TO_KG["qtl"] == 100 and UNIT_TO_KG["tonne"] == 1000


@pytest.mark.parametrize("bad", ["bag", "man", "", None, "MT"])  # MT = modern trade in the BRD
def test_unknown_unit_stops_with_clear_message(bad):
    with pytest.raises(UnitError, match="Unknown unit"):
        normalise_unit(bad)


@pytest.mark.parametrize("bad", ["", None, "abc", "nan", "inf"])
def test_bad_quantity_stops(bad):
    with pytest.raises(UnitError):
        to_kg(bad, "Kg")
