"""Search for farmer names and phone numbers outside the raw files (BRD A.4).

The search terms are built from the raw CSVs at run time and are never saved
or printed. Output is file paths and counts only, never the matched text.

    python src/check_pii.py                 # working tree + clean DuckDB tables
    python src/check_pii.py --git-refs      # also every local and remote branch
Exit code 1 if anything is found.
"""
from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from farmers import classify_type, clean_mobile

# The client's test/demo rows carry placeholder "names" that are also ordinary words.
PLACEHOLDER_NAME = re.compile(r"^(test|demo|dummy|sample)\b")
SKIP_DIRS = {".git", "venv", ".venv", "__pycache__", ".pytest_cache", "node_modules"}
MAX_BYTES = 5_000_000


def load_terms(raw_dir: Path) -> tuple[set[str], set[str]]:
    """(farmer names, farmer mobiles) from the raw files. Buyer names are excluded."""
    farmer_names, buyer_names, mobiles = set(), set(), set()
    for p in sorted(raw_dir.glob("*.csv")):
        with p.open(newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                name = (r.get("PARTY_NAME") or "").strip().lower()
                kind = classify_type(r.get("TYPE"))
                if kind == "purchase":
                    if len(name) >= 3 and not PLACEHOLDER_NAME.match(name):
                        farmer_names.add(name)
                    m = clean_mobile(r.get("MOBILE"))
                    if m:
                        mobiles.add(m)
                elif kind in ("sale", "dispatch") and name:
                    buyer_names.add(name)
    return farmer_names - buyer_names, mobiles


def _patterns(names: set[str], mobiles: set[str]):
    name_re = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + r")\b", re.I) if names else None
    mob_re = re.compile(r"(?<!\d)(?:" + "|".join(sorted(mobiles)) + r")(?!\d)") if mobiles else None
    return name_re, mob_re


def scan_tree(root: Path, names: set[str], mobiles: set[str], exclude: tuple[Path, ...] = ()) -> list[tuple[str, str]]:
    """Return [(relative path, 'name' | 'mobile')]. Never returns the matched text."""
    name_re, mob_re = _patterns(names, mobiles)
    exclude = tuple(e.resolve() for e in exclude)
    hits = []
    for p in root.rglob("*"):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        rp = p.resolve()
        if any(rp == e or e in rp.parents for e in exclude) or p.stat().st_size > MAX_BYTES:
            continue
        text = p.read_bytes().decode("utf-8", errors="ignore")
        rel = str(p.relative_to(root))
        if name_re and name_re.search(text):
            hits.append((rel, "name"))
        if mob_re and mob_re.search(text):
            hits.append((rel, "mobile"))
    return hits


def scan_clean_tables(db_path: Path, names: set[str], mobiles: set[str]) -> list[tuple[str, str]]:
    """Check every text column of every clean_* table in DuckDB."""
    import duckdb

    name_re, mob_re = _patterns(names, mobiles)
    con = duckdb.connect(str(db_path), read_only=True)
    hits = []
    for (t,) in con.execute("SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'clean\\_%' ESCAPE '\\'").fetchall():
        cols = [c for c, ty in con.execute(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name='{t}'").fetchall() if ty == "VARCHAR"]
        for c in cols:
            vals = "\n".join(v[0] for v in con.execute(f'SELECT DISTINCT "{c}" FROM "{t}" WHERE "{c}" IS NOT NULL').fetchall())
            if name_re and name_re.search(vals):
                hits.append((f"{t}.{c}", "name"))
            if mob_re and mob_re.search(vals):
                hits.append((f"{t}.{c}", "mobile"))
    con.close()
    return hits


def scan_git_refs(root: Path, names: set[str], mobiles: set[str]) -> list[tuple[str, str]]:
    """git grep every local and remote branch. Reports 'ref:path' only."""
    refs = subprocess.run(["git", "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"],
                          cwd=root, capture_output=True, text=True, check=True).stdout.split()
    hits = []
    with tempfile.TemporaryDirectory() as tmp:  # pattern files live outside the repo
        for kind, terms, flags in (("name", names, ["-i", "-w"]), ("mobile", mobiles, ["-w"])):
            if not terms:
                continue
            pf = Path(tmp) / f"{kind}.txt"
            pf.write_text("\n".join(sorted(terms)) + "\n")
            for ref in refs:
                out = subprocess.run(["git", "grep", "-I", "-l", "-F", *flags, "-f", str(pf), ref],
                                     cwd=root, capture_output=True, text=True).stdout.split()
                hits += [(o, kind) for o in out]
    return hits


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    ap.add_argument("--db-path", type=Path, default=Path("data/kolar_fresh.duckdb"))
    ap.add_argument("--git-refs", action="store_true")
    args = ap.parse_args()

    names, mobiles = load_terms(args.raw_dir)
    print(f"searching for {len(names)} farmer names and {len(mobiles)} phone numbers (values not shown)")
    root = Path(".")
    hits = scan_tree(root, names, mobiles, exclude=(Path("data/raw"), args.db_path, Path("data/private")))
    if args.db_path.exists():
        hits += scan_clean_tables(args.db_path, names, mobiles)
    if args.git_refs:
        hits += scan_git_refs(root, names, mobiles)
    if hits:
        print("PERSONAL DATA FOUND in:")
        for where, kind in sorted(set(hits)):
            print(f"  {where}  ({kind})")
        sys.exit(1)
    print("OK: no farmer names or phone numbers found.")


if __name__ == "__main__":
    main()
