"""Bronze: download today's list of all trials in Spain from the EU register
(CTIS, euclinicaltrials.eu) and save it as one folder per day:

    data/bronze/ctis/YYYY-MM-DD/trials.csv, meta.json

REec says where a trial runs (hospitals); CTIS says when (its status in Spain, the approval date).

The full list or nothing: if CTIS refuses a page or a trial is missing, the day is not saved.
The values are as CTIS gives them. Only the columns in KEEP are saved: the long texts
(titles, endpoints) are most of the 12 MB, and a few contain email addresses.
"""

import json
import time
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

SEARCH = "https://euclinicaltrials.eu/ctis-public-api/search"
SPAIN = 724            # Spain's country number in CTIS
PAGE_SIZE = 100
PAUSE = 1              # seconds between pages: CTIS blocks computers that ask too fast
BRONZE = Path(__file__).resolve().parent.parent / "data" / "bronze" / "ctis"

KEEP = ["ctNumber",         # EU trial number, the same as IDENTIFICADOR in REec
        "ctStatus",         # status of the whole trial
        "trialCountries",   # status in each country, "Spain:4"
        "decisionDate",     # approval date in each country, "ES: 23/12/2026"
        "trialPhase",
        "startDateEU", "endDateEU", "endDate",   # empty until they happen
        "lastUpdated"]


def get_page(session, page):
    """One page of the list of trials in Spain, newest decision first."""
    body = {"pagination": {"page": page, "size": PAGE_SIZE},
            "sort": {"property": "decisionDate", "direction": "DESC"},
            "searchCriteria": {"msc": [SPAIN]}}
    r = session.post(SEARCH, json=body, timeout=60)
    r.raise_for_status()                 # stop at the first refusal, don't insist
    return r.json()


def download_list():
    """All pages, one after the other. Returns the trials and the total CTIS says it has."""
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (barcelona-clinical-trials)"})
    trials, page = [], 1
    while True:
        data = get_page(session, page)
        trials += data["data"]
        if not data["pagination"]["nextPage"]:
            return trials, data["pagination"]["totalRecords"]
        page += 1
        time.sleep(PAUSE)


def check_complete(trials, total):
    """Every trial once, and as many as CTIS says. Stops the run if not."""
    unique = len({t["ctNumber"] for t in trials})
    if unique == 0 or unique != total:
        raise SystemExit(f"CTIS list not complete: {unique} different trials, CTIS says {total}.")
    return unique


def to_table(trials):
    """One row per trial, only the columns we keep. Lists become text: "Spain:4 | France:2"."""
    table = pd.DataFrame(trials).reindex(columns=KEEP)
    table["trialCountries"] = table["trialCountries"].map(
        lambda countries: " | ".join(countries) if isinstance(countries, list) else countries)
    return table.sort_values("ctNumber")      # same order every day, so days are easy to compare


def check_columns(table):
    """The columns the map depends on must be filled in. Stops the run if CTIS changed them."""
    filled = {"status in Spain": table["trialCountries"].astype(str).str.contains(r"Spain:\d").mean(),
              "approval date in Spain": table["decisionDate"].astype(str).str.contains(r"ES: ?\d").mean(),
              "phase": table["trialPhase"].notna().mean()}
    for name, share in filled.items():
        if share < 0.95:
            raise SystemExit(f"CTIS: only {share:.0%} of trials have a {name}. Nothing saved.")


def write_bronze(table, snapshot, total):
    """Write one folder for the day. Refuses to touch a day that is already saved."""
    folder = BRONZE / snapshot
    if folder.exists():
        raise SystemExit(f"{folder} already exists: bronze is never overwritten. Nothing saved.")
    folder.mkdir(parents=True)
    table.to_csv(folder / "trials.csv", index=False)
    meta = {"source": "CTIS (EMA), euclinicaltrials.eu, public search",
            "filters": "trials in Spain",
            "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "search_trials": total,
            "snapshot_date": snapshot,
            "rows": {"trials": len(table)}}
    (folder / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(f"saved ctis/{snapshot}/trials.csv: {len(table)} trials")


if __name__ == "__main__":
    trials, total = download_list()
    check_complete(trials, total)
    table = to_table(trials)
    check_columns(table)
    write_bronze(table, date.today().isoformat(), total)
