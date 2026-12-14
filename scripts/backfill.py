"""One time only: put 1 Dec 2026, downloaded by hand before ingest.py existed, into bronze.
The source is the Excel export in data/raw/ (private). From 14 Dec on, the daily
GitHub Action writes bronze itself.

Same rules as ingest.py: personal columns dropped, a day already saved is never overwritten.
REec keeps no history, so no other past day can be recovered.

Run from the repository folder:  python3 scripts/backfill.py
"""

from pathlib import Path

from ingest import check, read_sheets, write_bronze

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

# 1 Dec: from the Excel file, read exactly like a fresh download
excel = RAW / "reec_barcelona_recruiting_20261201.xls"
tables = read_sheets(excel.read_bytes())
folder = write_bronze(tables, "2026-12-01", {
    "source": "REec (AEMPS), reec.aemps.es, Excel export",
    "filters": "province Barcelona, status recruiting",
    "downloaded_at": "2026-12-01, by hand from the website (backfilled)",
    "search_trials": None,      # the search count was not recorded that day
})
check(folder, None)
