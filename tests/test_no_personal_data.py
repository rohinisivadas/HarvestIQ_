"""Leak test (BRD A.4, acceptance rule 6).

Part 1 proves the scanner works, using made-up data, so it runs everywhere (CI too).
Part 2 scans the real repo and clean tables, and runs only where data/raw exists.
"""
import csv
from pathlib import Path

import pytest

from check_pii import load_terms, scan_clean_tables, scan_tree

HEADER = ["TXN_NO", "TYPE", "PARTY_CODE", "PARTY_NAME", "MOBILE"]
ROOT = Path(__file__).resolve().parents[1]


def make_raw(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    with (raw / "a.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerow(["1", "PUR", "F1", "Zzyzx Qwerty", "9876543210"])
        w.writerow(["2", "SALE", "K1", "Fresh Buyers Ltd", ""])
        w.writerow(["3", "PUR", "F2", "Fresh Buyers Ltd", ""])  # also a buyer -> not a farmer term
    return raw


def test_terms_exclude_buyer_names(tmp_path):
    names, mobiles = load_terms(make_raw(tmp_path))
    assert names == {"zzyzx qwerty"} and mobiles == {"9876543210"}


def test_scanner_finds_planted_name_and_phone(tmp_path):
    names, mobiles = load_terms(make_raw(tmp_path))
    out = tmp_path / "repo"
    out.mkdir()
    (out / "leak1.log").write_text("processing ZZYZX QWERTY now")
    (out / "leak2.txt").write_text("call 9876543210.")
    (out / "ok.txt").write_text("farmer F001 bought 150 kg; id 19876543210 is longer")
    hits = set(scan_tree(out, names, mobiles))
    assert hits == {("leak1.log", "name"), ("leak2.txt", "mobile")}


def test_scanner_never_returns_matched_text(tmp_path):
    names, mobiles = load_terms(make_raw(tmp_path))
    out = tmp_path / "repo"
    out.mkdir()
    (out / "x.txt").write_text("Zzyzx Qwerty 9876543210")
    flat = " ".join(" ".join(h) for h in scan_tree(out, names, mobiles)).lower()
    assert "zzyzx" not in flat and "9876543210" not in flat


raw_dir = ROOT / "data" / "raw"
db_path = ROOT / "data" / "kolar_fresh.duckdb"


@pytest.mark.skipif(not raw_dir.exists(), reason="raw client files not on this machine")
def test_repo_working_tree_has_no_personal_data():
    names, mobiles = load_terms(raw_dir)
    assert names and mobiles
    hits = scan_tree(ROOT, names, mobiles, exclude=(raw_dir, db_path, ROOT / "data" / "private"))
    assert hits == [], f"personal data found in: {sorted(set(hits))}"


@pytest.mark.skipif(not (raw_dir.exists() and db_path.exists()), reason="needs raw files and built DuckDB")
def test_clean_tables_have_no_personal_data():
    names, mobiles = load_terms(raw_dir)
    assert scan_clean_tables(db_path, names, mobiles) == []
