"""Download the REec export for recruiting trials in Barcelona province and
save it as a dated snapshot in a local SQLite database (data/raw/atlas_raw.sqlite).

Personal data is dropped in memory, before anything is written to disk:
the Excel file itself is never saved.

It also writes the latest sites snapshot to a public CSV (data/reec_sites_latest.csv),
which the notebooks read, so anyone can run them without the database.

Run from the repository folder:  python3 scripts/fetch_reec.py
Only rewrite the public CSV from the database:  python3 scripts/fetch_reec.py --export
"""

import io
import json
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

BASE = "https://reec.aemps.es/reec"
PROVINCE_BARCELONA = 8            # REec's own number for Barcelona (from its province list)
PAUSE = 1                         # seconds between requests, to be polite to a public server
DATA = Path(__file__).resolve().parent.parent / "data"
DB = DATA / "raw" / "atlas_raw.sqlite"           # private to this machine (git ignores data/raw/)
PUBLIC_SITES = DATA / "reec_sites_latest.csv"    # public: latest snapshot of the sites table

# What we keep from each sheet. Everything else is dropped.
KEEP = {
    "DATOS GENERALES": None,      # one row per trial; no personal fields, keep all columns
    "CENTROS": ["IDENTIFICADOR", "NOMBRE CENTRO", "LOCALIDAD CENTRO", "PROVINCIA",
                "COMUNIDAD AUTÓNOMA", "ESTADO", "FECHA NO INICIADO",
                "FECHA ACTIVACIÓN", "FECHA CIERRE"],          # DEPARTAMENTO dropped: free text, some personal emails
    "PROMOTOR": ["IDENTIFICADOR", "NOMBRE PROMOTOR", "TIPO PROMOTOR", "PAIS"],
                                                              # address, contact person, phone, funder dropped
}
TABLE_NAMES = {"DATOS GENERALES": "trials", "CENTROS": "sites", "PROMOTOR": "sponsors"}


def download_export():
    """Repeat what the browser does: open a session, search, filter, export."""
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (barcelona-clinical-trials)",
                      "X-Requested-With": "XMLHttpRequest"})   # without this the server answers empty

    s.get(f"{BASE}/public/advancedsearch.html", timeout=30)
    s.post(f"{BASE}/user/get", timeout=30)                    # first request opens the server session
    time.sleep(PAUSE)

    s.post(f"{BASE}/buscador/getEstudiosIdByAdvancedFields",  # 1. search: province = Barcelona
           data="value=" + json.dumps({"idProvincia": PROVINCE_BARCELONA}),
           headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"},
           timeout=60)
    time.sleep(PAUSE)

    r = s.post(f"{BASE}/buscador/getEstudiosIdByFiltro",       # 2. filter: recruiting
               data=json.dumps({"queryReclutando": "on"}),
               headers={"Content-Type": "application/json; charset=utf-8"},
               timeout=180)
    n_trials = len((r.json() or {}).get("results") or [])
    print(f"search: {n_trials} recruiting trials in Barcelona province")
    if n_trials == 0:
        sys.exit("No trials found: the REec site may have changed. Nothing saved.")
    time.sleep(PAUSE)

    options = {"xlsDetalle": "on", "xlsPromotor": "on", "xlsCentros": "on", "xlsEsp": "on"}
    r = s.get(f"{BASE}/buscador/generarExcel",                 # 3. export the sheets we need
              params={"options": json.dumps(options)}, timeout=600)
    r.raise_for_status()
    print(f"export: {len(r.content) / 1e6:.1f} MB")
    return r.content, n_trials


def read_sheets(excel_bytes):
    """Read the sheets we need and drop personal columns (all in memory)."""
    tables = {}
    for sheet, columns in KEEP.items():
        df = pd.read_excel(io.BytesIO(excel_bytes), sheet_name=sheet, header=1)  # row 0 is empty
        df = df.drop(columns=df.columns[0])                                      # first column is empty
        if columns is not None:
            df = df[columns]
        tables[TABLE_NAMES[sheet]] = df
    return tables


def save_snapshot(tables, snapshot):
    """Append the tables to SQLite, each row stamped with the download date."""
    DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        existing = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='trials'").fetchone()
        if existing and con.execute("SELECT 1 FROM trials WHERE snapshot_date = ? LIMIT 1",
                                    (snapshot,)).fetchone():
            sys.exit(f"A snapshot for {snapshot} is already saved. Nothing added.")
        for name, df in tables.items():
            df = df.assign(snapshot_date=snapshot)
            df.to_sql(name, con, if_exists="append", index=False)
            print(f"saved {name}: {len(df)} rows")


def check(snapshot, n_trials):
    """Row counts per snapshot, and the trial count must match the search."""
    with sqlite3.connect(DB) as con:
        print(pd.read_sql("SELECT snapshot_date, COUNT(*) AS trials, COUNT(DISTINCT IDENTIFICADOR) AS unique_ids "
                          "FROM trials GROUP BY snapshot_date ORDER BY snapshot_date", con))
        saved = con.execute("SELECT COUNT(DISTINCT IDENTIFICADOR) FROM trials WHERE snapshot_date = ?",
                            (snapshot,)).fetchone()[0]
    print("check:", "OK" if saved == n_trials else f"MISMATCH ({saved} saved vs {n_trials} found)")


def export_public():
    """Write the latest sites snapshot to the public CSV (overwritten each refresh)."""
    with sqlite3.connect(DB) as con:
        sites = pd.read_sql("SELECT * FROM sites "
                            "WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM sites)", con)
    sites.to_csv(PUBLIC_SITES, index=False)
    print(f"public: {PUBLIC_SITES.relative_to(DATA.parent)}, {len(sites)} rows, "
          f"snapshot {sites['snapshot_date'].iloc[0]}")


if __name__ == "__main__":
    if "--export" not in sys.argv:
        today = date.today().isoformat()
        excel_bytes, n_trials = download_export()
        tables = read_sheets(excel_bytes)
        save_snapshot(tables, today)
        check(today, n_trials)
    export_public()
