"""Test: can this machine reach the two registers?

Prints counts only. Nothing is saved, and no personal data is printed
(GitHub Action logs of a public repository are public).
"""

import requests

from fetch_reec import download_export

# 1. REec: the same search and export as fetch_reec.py, kept in memory only
excel_bytes, n_trials = download_export()
print(f"REec OK: {n_trials} trials, export {len(excel_bytes) / 1e6:.1f} MB (not saved)")

# 2. CTIS: one page of the search for trials in Spain (724 = Spain)
body = {"pagination": {"page": 1, "size": 20},
        "sort": {"property": "decisionDate", "direction": "DESC"},
        "searchCriteria": {"msc": [724]}}
r = requests.post("https://euclinicaltrials.eu/ctis-public-api/search", json=body, timeout=60)
r.raise_for_status()
print(f"CTIS OK: {r.json()['pagination']['totalRecords']} trials in Spain")
