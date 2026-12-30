import hashlib
import shutil
from pathlib import Path

import duckdb
import pytest

from load_agmarknet import AgmarknetError, run

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql" / "public_prices.sql"
HEADER = ("State/UT,District,Market,Commodity Group,Commodity,Variety,Grade,Min Price,Max Price,"
          "Modal Price,Price Unit,Arrival Quantity,Arrival Unit,Arrival Date")
TITLE = ",,,,,,,Daily Price Arrival Report-01-12-2025 to 30-11-2026 for Karnataka,,,,,,"
GOOD = 'Karnataka,Kolar,Kolar APMC,Vegetables,Tomato,Tomato,Local,300.00,"2,000.00","1,060.00",Rs./Quintal,"1,125.00",Metric Tonnes,{d}'
NAME = "agmarknet_kolar_apmc_tomato_x_downloaded_2026-12-20.csv"


def write(folder: Path, rows, name=NAME, manifest=False):
    folder.mkdir(exist_ok=True)
    p = folder / name
    p.write_text("\r\n".join([TITLE, HEADER, *rows]) + "\r\n")
    if manifest:
        (folder / "CHECKSUMS.sha256").write_text(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {name}\n")
    return p


def go(tmp_path, rows, **kw):
    d = tmp_path / "pub"
    write(d, rows, **kw)
    return run(d, tmp_path / "t.duckdb", SQL)


def test_conversion_and_tables(tmp_path):
    go(tmp_path, [GOOD.format(d="30-11-2026"), GOOD.format(d="28-11-2026")])
    con = duckdb.connect(str(tmp_path / "t.duckdb"))
    r = con.execute("SELECT modal_price_rs_kg, max_price_rs_kg, arrivals_kg, district FROM public_price_daily WHERE market_date = DATE '2026-11-30'").fetchone()
    assert r == (pytest.approx(10.6), pytest.approx(20.0), pytest.approx(1_125_000), "Kolar")


def test_missing_days_listed_not_filled(tmp_path):
    out = go(tmp_path, [GOOD.format(d="30-11-2026"), GOOD.format(d="28-11-2026")])
    con = duckdb.connect(str(tmp_path / "t.duckdb"))
    assert con.execute("SELECT COUNT(*) FROM public_price_daily").fetchone()[0] == 2
    assert con.execute("SELECT COUNT(*) FROM public_missing_days").fetchone()[0] == 365 - 2
    assert ("Kolar APMC", __import__("datetime").date(2026, 11, 29), "Sunday") in out["missing"]


def test_source_log_records_file_and_download_date(tmp_path):
    go(tmp_path, [GOOD.format(d="30-11-2026")])
    con = duckdb.connect(str(tmp_path / "t.duckdb"))
    f, h, dl = con.execute("SELECT source_file, sha256, downloaded_on FROM public_source_log").fetchone()
    assert f == NAME and len(h) == 64 and str(dl) == "2026-12-20"


def test_raw_file_is_never_changed(tmp_path):
    p = write(tmp_path / "pub", [GOOD.format(d="30-11-2026")])
    before = p.read_bytes()
    run(tmp_path / "pub", tmp_path / "t.duckdb", SQL)
    assert p.read_bytes() == before


@pytest.mark.parametrize("cid,row", [
    ("C03", GOOD.replace("Kolar APMC", "Mulbagal APMC").format(d="30-11-2026")),
    ("C04", GOOD.replace("Tomato,Tomato", "Potato,Potato").format(d="30-11-2026")),
    ("C05", GOOD.replace("Rs./Quintal", "Rs./Kg").format(d="30-11-2026")),
    ("C06", GOOD.replace("Metric Tonnes", "Quintal").format(d="30-11-2026")),
    ("C07", GOOD.format(d="31-02-2026")),
    ("C08", GOOD.format(d="01-12-2026")),
    ("C09", GOOD.replace('"1,060.00"', "abc").format(d="30-11-2026")),
    ("C10", GOOD.replace("300.00", "0.00").format(d="30-11-2026")),
    ("C11", GOOD.replace('"1,060.00"', "250.00").format(d="30-11-2026")),
    ("C11", GOOD.replace('"1,060.00"', '"2,500.00"').format(d="30-11-2026")),
    ("C12", GOOD.replace('"1,125.00"', "-5").format(d="30-11-2026")),
])
def test_each_check_stops_the_run(tmp_path, cid, row):
    with pytest.raises(AgmarknetError, match=rf"\[{cid}\]"):
        go(tmp_path, [row])


def test_duplicate_market_variety_day_stops(tmp_path):
    with pytest.raises(AgmarknetError, match=r"\[C14\]"):
        go(tmp_path, [GOOD.format(d="30-11-2026")] * 2)


def test_wrong_columns_stop(tmp_path):
    d = tmp_path / "pub"
    d.mkdir()
    (d / NAME).write_text("\r\n".join([TITLE, HEADER.replace("Grade", "Quality"), GOOD.format(d="30-11-2026")]))
    with pytest.raises(AgmarknetError, match=r"\[C01\]"):
        run(d, tmp_path / "t.duckdb", SQL)


def test_file_name_must_carry_download_date(tmp_path):
    with pytest.raises(AgmarknetError, match=r"\[C01\]"):
        go(tmp_path, [GOOD.format(d="30-11-2026")], name="Daily_Price_Arrival_Report.csv")


def test_edited_file_fails_checksum(tmp_path):
    d = tmp_path / "pub"
    p = write(d, [GOOD.format(d="30-11-2026")], manifest=True)
    p.write_text(p.read_text().replace("300.00", "310.00"))
    with pytest.raises(AgmarknetError, match=r"\[C02\]"):
        run(d, tmp_path / "t.duckdb", SQL)


# Regression on the real downloads kept in the repo
REAL = ROOT / "data" / "public" / "agmarknet"


@pytest.mark.skipif(not list(REAL.glob("agmarknet_*.csv")), reason="public files not present")
def test_real_files(tmp_path):
    out = run(REAL, tmp_path / "t.duckdb", SQL)
    by = {m: (n, dm) for m, n, _, dm, *_ in out["log"]}
    assert by["Kolar APMC"] == (365, 0)
    assert by["Chintamani APMC"] == (357, 8)
    assert len(out["missing"]) == 8
