"""Test: can this machine reach the two registers?

Prints counts only. Nothing is saved, and no personal data is printed
(GitHub Action logs of a public repository are public).
"""

import time

from ingest import download_export
from ingest_ctis import check_complete, download_list

# 1. REec: the same search and export as ingest.py, kept in memory only
excel_bytes, n_trials = download_export()
print(f"REec OK: {n_trials} trials, export {len(excel_bytes) / 1e6:.1f} MB (not saved)")

# 2. CTIS: the full list of trials in Spain, page by page, kept in memory only
start = time.time()
trials, total = download_list()
n = check_complete(trials, total)
print(f"CTIS OK: {n} of {total} trials in Spain, {time.time() - start:.0f} seconds (not saved)")
