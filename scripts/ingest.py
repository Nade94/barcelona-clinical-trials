"""Bronze: download today's REec export for recruiting trials in Barcelona province
and save it, untouched, as one folder of CSVs per day:

    data/bronze/reec/YYYY-MM-DD/trials.csv, sites.csv, sponsors.csv, meta.json

The only change to the raw data: personal columns are dropped in memory,
before anything is written. The Excel file itself is never saved.

Run from the repository folder:  python3 scripts/ingest.py
"""

import io
import json
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

BASE = "https://reec.aemps.es/reec"
PROVINCE_BARCELONA = 8            # REec's own number for Barcelona (from its province list)
PAUSE = 1                         # seconds between requests, to be polite to a public server
BRONZE = Path(__file__).resolve().parent.parent / "data" / "bronze" / "reec"

# What we keep from each sheet, and the file it goes to. Everything else is dropped.
KEEP = {
    "DATOS GENERALES": ("trials", None),          # one row per trial; no personal fields, keep all columns
    "CENTROS": ("sites", ["IDENTIFICADOR", "NOMBRE CENTRO", "LOCALIDAD CENTRO", "PROVINCIA",
                          "COMUNIDAD AUTÓNOMA", "ESTADO", "FECHA NO INICIADO",
                          "FECHA ACTIVACIÓN", "FECHA CIERRE"]),   # DEPARTAMENTO dropped: free text, some personal emails
    "PROMOTOR": ("sponsors", ["IDENTIFICADOR", "NOMBRE PROMOTOR", "TIPO PROMOTOR", "PAIS"]),
                                                  # address, contact person, phone, funder dropped
}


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
    for sheet, (name, columns) in KEEP.items():
        df = pd.read_excel(io.BytesIO(excel_bytes), sheet_name=sheet, header=1)  # row 0 is empty
        df = df.drop(columns=df.columns[0])                                      # first column is empty
        if columns is not None:
            df = df[columns]
        tables[name] = df
    return tables


def write_bronze(tables, snapshot, meta):
    """Write one folder for the day. Refuses to touch a day that is already saved."""
    folder = BRONZE / snapshot
    if folder.exists():
        sys.exit(f"{folder} already exists: bronze is never overwritten. Nothing saved.")
    folder.mkdir(parents=True)
    for name, df in tables.items():
        df.to_csv(folder / f"{name}.csv", index=False)
        print(f"saved {name}.csv: {len(df)} rows")
    meta = {**meta, "snapshot_date": snapshot,
            "rows": {name: len(df) for name, df in tables.items()}}
    (folder / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    return folder


def check(folder, n_search):
    """The trials saved must match what the search found."""
    saved = pd.read_csv(folder / "trials.csv")["IDENTIFICADOR"].nunique()
    if n_search is None:
        print(f"check: {saved} trials saved (no search count to compare)")
    elif saved == n_search:
        print(f"check: OK ({saved} trials)")
    else:
        print(f"check: MISMATCH, {saved} trials saved vs {n_search} found by the search")


if __name__ == "__main__":
    today = date.today().isoformat()
    excel_bytes, n_search = download_export()
    tables = read_sheets(excel_bytes)
    folder = write_bronze(tables, today, {
        "source": "REec (AEMPS), reec.aemps.es, Excel export",
        "filters": "province Barcelona, status recruiting",
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "search_trials": n_search,
    })
    check(folder, n_search)
