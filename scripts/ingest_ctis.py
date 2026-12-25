"""EU register (CTIS, euclinicaltrials.eu): download the list of all trials in Spain.

REec says where a trial runs (hospitals); CTIS says when (its status in Spain, the approval date).
For now this only downloads the list and checks it is complete. Nothing is saved yet.
"""

import time

import requests

SEARCH = "https://euclinicaltrials.eu/ctis-public-api/search"
SPAIN = 724            # Spain's country number in CTIS
PAGE_SIZE = 100
PAUSE = 1              # seconds between pages: CTIS blocks computers that ask too fast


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
