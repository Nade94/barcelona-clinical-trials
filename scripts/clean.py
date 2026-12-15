"""Silver: clean each bronze day with rules.py and save it as one folder per day.

    data/silver/YYYY-MM-DD/sites.csv     one row per trial and hospital (Barcelona only)
    data/silver/YYYY-MM-DD/sponsors.csv  one row per trial, with a clean sponsor name
    data/silver/YYYY-MM-DD/trials.csv    one row per trial, as downloaded

Every file starts with a snapshot_date column, so days can be stacked in gold.

Run from the repository folder:
    python3 scripts/clean.py             clean every bronze day that has no silver yet
    python3 scripts/clean.py --rebuild   clean every bronze day again (after a rule changes)
"""

import sys
from pathlib import Path

import pandas as pd

import rules

ROOT = Path(__file__).resolve().parent.parent
BRONZE = ROOT / "data" / "bronze" / "reec"
SILVER = ROOT / "data" / "silver"

# A run fails, and saves nothing for that day, if fewer site rows than this match a hospital.
# Normal is 97.4 to 97.5% (1 to 15 Dec). A big drop means REec changed its names or format.
MIN_MATCH_RATE = 95.0


def clean_day(day):
    """Clean one bronze day. Returns the three silver tables and a small report."""
    folder = BRONZE / day
    raw_sites = pd.read_csv(folder / "sites.csv")
    raw_sponsors = pd.read_csv(folder / "sponsors.csv")
    trials = pd.read_csv(folder / "trials.csv")

    # Sites: rules 1, 3 and 4, then rule 5 (one row per trial and hospital)
    bcn = rules.add_hospital(rules.barcelona_only(raw_sites))
    sites = rules.one_status_per_hospital(bcn).sort_values(["IDENTIFICADOR", "hospital"])

    # Sponsors: rules 7 and 8
    sponsors = rules.add_sponsor(rules.countries_to_english(raw_sponsors))

    tables = {"sites": sites, "sponsors": sponsors, "trials": trials}
    for name, table in tables.items():
        table.insert(0, "snapshot_date", day)

    unmatched = bcn.loc[bcn["hospital"].str.startswith("Other: "), "hospital"]
    report = {
        "trials": trials["IDENTIFICADOR"].nunique(),
        "site rows in Barcelona": len(bcn),
        "trial and hospital pairs": len(sites),
        "status conflicts resolved": len(bcn) - len(sites),
        "hospitals": sites["hospital"].nunique(),
        "site rows matched to a hospital (%)": round(100 * (1 - len(unmatched) / len(bcn)), 1),
        "unmatched names": set(unmatched.str.removeprefix("Other: ")),
        "sponsors": sponsors["sponsor"].nunique(),
        "sponsor rows": len(sponsors),
    }
    return tables, report


def unmatched_before(day):
    """Unmatched names in the latest earlier silver day (not 'yesterday': a day can be missing)."""
    earlier = sorted(d.name for d in SILVER.glob("????-??-??") if d.name < day)
    if not earlier:
        return None
    sites = pd.read_csv(SILVER / earlier[-1] / "sites.csv")
    other = sites.loc[sites["hospital"].str.startswith("Other: "), "hospital"]
    return earlier[-1], set(other.str.removeprefix("Other: "))


def main():
    rebuild = "--rebuild" in sys.argv
    days = sorted(d.name for d in BRONZE.glob("????-??-??"))
    todo = [d for d in days if rebuild or not (SILVER / d).exists()]
    if not todo:
        print("Silver is up to date: nothing to clean.")
        return

    for day in todo:                       # oldest first, so each day can look back
        tables, report = clean_day(day)
        rate = report["site rows matched to a hospital (%)"]
        if rate < MIN_MATCH_RATE:
            print(f"\nFAILED {day}: only {rate}% of site rows matched a hospital "
                  f"(minimum {MIN_MATCH_RATE}%). Nothing saved for this day.")
            print("Unmatched names:", *sorted(report["unmatched names"]), sep="\n  ")
            sys.exit(1)
        out = SILVER / day
        out.mkdir(parents=True, exist_ok=True)
        for name, table in tables.items():
            table.to_csv(out / f"{name}.csv", index=False)

        print(f"\nSilver {day}")
        for key, value in report.items():
            if key != "unmatched names":
                print(f"  {key}: {value:,}" if isinstance(value, int) else f"  {key}: {value}")
        before = unmatched_before(day)
        if before is None:
            print(f"  unmatched names: {len(report['unmatched names'])} (first day, nothing to compare)")
        else:
            prev_day, prev_names = before
            new = sorted(report["unmatched names"] - prev_names)
            print(f"  unmatched names: {len(report['unmatched names'])}, new since {prev_day}: {len(new)}")
            for name in new:
                print(f"    NEW: {name}")


if __name__ == "__main__":
    main()
