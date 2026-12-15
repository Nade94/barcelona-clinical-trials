"""Check that rules.py gives the same results as the notebooks, on the 1 Dec data.

The expected numbers are the outputs saved in 01_hospitals and 02_sponsors.
If a rule changes on purpose, these numbers change too: update them here.

Run from the repository folder:  python3 scripts/check_rules.py
"""

from pathlib import Path

import pandas as pd

import rules

DAY = Path(__file__).resolve().parent.parent / "data" / "bronze" / "reec" / "2026-12-01"

EXPECTED = {
    # 01_hospitals
    "Barcelona site rows": 3651,
    "raw site names": 237,
    "hospitals": 75,
    "trial and hospital pairs": 3419,
    "Vall d'Hebron trials": 941,
    "Vall d'Hebron not started": 301,
    # 02_sponsors
    "sponsor rows": 1542,
    "raw sponsor names": 599,
    "sponsors after rules": 579,
    "sponsors with both types": 9,
    "sponsors based in Spain": 261,
    "AstraZeneca trials": 70,
    "top 15 sponsors, trials": 549,
}

sites = pd.read_csv(DAY / "sites.csv")
bcn = rules.add_hospital(rules.barcelona_only(sites))
pairs = rules.one_status_per_hospital(bcn)
vh = pairs[pairs["hospital"] == "Vall d'Hebron"]

sponsors = rules.add_sponsor(rules.countries_to_english(pd.read_csv(DAY / "sponsors.csv")))
types = sponsors.groupby("sponsor")["TIPO PROMOTOR"].nunique()
per_sponsor = sponsors.groupby("sponsor")["IDENTIFICADOR"].nunique().sort_values(ascending=False)

GOT = {
    "Barcelona site rows": len(bcn),
    "raw site names": bcn["NOMBRE CENTRO"].nunique(),
    "hospitals": bcn["hospital"].nunique(),
    "trial and hospital pairs": len(pairs),
    "Vall d'Hebron trials": vh["IDENTIFICADOR"].nunique(),
    "Vall d'Hebron not started": (vh["ESTADO"] == "No iniciado").sum(),
    "sponsor rows": len(sponsors),
    "raw sponsor names": sponsors["NOMBRE PROMOTOR"].nunique(),
    "sponsors after rules": sponsors["sponsor"].nunique(),
    "sponsors with both types": (types > 1).sum(),
    "sponsors based in Spain": (sponsors["PAIS"] == "Spain").sum(),
    "AstraZeneca trials": per_sponsor["AstraZeneca"],
    "top 15 sponsors, trials": per_sponsor.head(15).sum(),
}

failed = 0
for name, expected in EXPECTED.items():
    ok = GOT[name] == expected
    failed += not ok
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {GOT[name]} (notebook: {expected})")

print(f"\n{len(EXPECTED) - failed} of {len(EXPECTED)} match the notebooks.")
raise SystemExit(1 if failed else 0)
