"""Bronze: download today's REec exports for Barcelona province and save them, untouched,
as one folder of CSVs per day. Two groups, by REec's status of the whole trial:

    data/bronze/reec/YYYY-MM-DD/
        trials.csv, sites.csv, sponsors.csv                                        recruiting
        trials_not_started.csv, sites_not_started.csv, sponsors_not_started.csv    not started
        meta.json

Both groups or nothing: if one download fails, the day is not saved, so trials never
seem to disappear for a day and come back as new.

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


# The two groups: REec's name for the filter, the status every trial in it must have,
# and the ending of its file names (recruiting keeps the names it always had).
GROUPS = {
    "recruiting":  {"filter": "queryReclutando", "status": "Reclutando",  "ending": ""},
    "not started": {"filter": "queryNoIniciado", "status": "No iniciado", "ending": "_not_started"},
}


def download_export(group="recruiting"):
    """Repeat what the browser does: open a session, search, filter by status, export."""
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

    r = s.post(f"{BASE}/buscador/getEstudiosIdByFiltro",       # 2. filter: the status of the group
               data=json.dumps({GROUPS[group]["filter"]: "on"}),
               headers={"Content-Type": "application/json; charset=utf-8"},
               timeout=180)
    n_trials = len((r.json() or {}).get("results") or [])
    print(f"search: {n_trials} {group} trials in Barcelona province")
    if n_trials == 0:
        sys.exit(f"No {group} trials found: the REec site may have changed. Nothing saved.")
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


def check_group(tables, group, n_search):
    """Before saving: all the trials the search found, and all with the status we asked for."""
    trials = tables["trials"]
    saved = trials["IDENTIFICADOR"].nunique()
    statuses = set(trials["ESTADO"])
    if saved != n_search:
        sys.exit(f"{group}: {saved} trials in the export, {n_search} in the search. Nothing saved.")
    if statuses != {GROUPS[group]["status"]}:
        sys.exit(f"{group}: unexpected status in the export: {statuses}. Nothing saved.")
    print(f"check: OK ({saved} {group} trials)")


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
    tables, found = {}, {}
    for group, info in GROUPS.items():             # download and check both before saving anything
        excel_bytes, found[group] = download_export(group)
        sheets = read_sheets(excel_bytes)
        check_group(sheets, group, found[group])
        tables.update({name + info["ending"]: df for name, df in sheets.items()})
        time.sleep(PAUSE)

    both = set(tables["trials"]["IDENTIFICADOR"]) & set(tables["trials_not_started"]["IDENTIFICADOR"])
    if both:       # possible if REec changes a status between the two downloads
        print(f"note: {len(both)} trials are in both groups: {sorted(both)}")

    write_bronze(tables, today, {
        "source": "REec (AEMPS), reec.aemps.es, Excel export",
        "filters": "province Barcelona, status recruiting; and, in the _not_started files, status not started",
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "search_trials": found["recruiting"],
        "search_trials_not_started": found["not started"],
    })
