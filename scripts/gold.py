"""Gold: the small tables the interactive post reads, rebuilt from silver on every run.

    data/gold/hospitals.json         latest day: trials per hospital, by site status, with lat and lon
    data/gold/hospitals_by_day.json  the same counts for every day (for trends)
    data/gold/new.json               trials new since the latest earlier day
    data/gold/sponsors.json          latest day: trials per sponsor, type and country
    data/gold/sponsor_hospitals.json latest day: trials per sponsor and hospital, by site status (the map's company picker)

Every file says which day it describes and what its numbers are counted out of
(decision 30 Nov: every number shows its base).

Run from the repository folder:  python3 scripts/gold.py
"""

import json
import re
from pathlib import Path

import pandas as pd

import rules

ROOT = Path(__file__).resolve().parent.parent
SILVER = ROOT / "data" / "silver"
GOLD = ROOT / "data" / "gold"
LOCATIONS = ROOT / "data" / "reference" / "hospital_locations.csv"   # where each clean hospital is, for the map

STATUS_KEYS = {"Activo": "active", "No iniciado": "not_started", "Finalizado": "finished"}


def load(day, name):
    return pd.read_csv(SILVER / day / f"{name}.csv")


def area(raw):
    """'Enfermedades [C] - Cáncer [C04] ' -> 'Cáncer'."""
    if pd.isna(raw):
        return None
    text = str(raw).split(" - ")[-1]
    return re.sub(r"\s*\[[^\]]*\]", "", text).strip()


def hospital_counts(sites):
    """One row per hospital: trials by site status, and the total.
    Silver already has one row per trial and hospital, so counting rows counts trials."""
    matched = sites[~sites["hospital"].str.startswith("Other: ")]
    table = (matched.pivot_table(index="hospital", columns="ESTADO", values="IDENTIFICADOR",
                                 aggfunc="nunique", fill_value=0)
                    .rename(columns=STATUS_KEYS))
    for col in STATUS_KEYS.values():
        if col not in table:
            table[col] = 0
    table = table[list(STATUS_KEYS.values())]
    table["total"] = table.sum(axis=1)
    table = table.reset_index()
    # ties broken by name, so every machine (laptop, GitHub) writes the same order
    return table.sort_values(["total", "not_started", "hospital"], ascending=[False, False, True]).reset_index(drop=True)


def add_locations(table):
    """Join lat and lon from data/reference/hospital_locations.csv (one row per clean hospital name).
    A hospital with no row, or an empty row, gets lat and lon None: it stays in the list, off the map."""
    places = pd.read_csv(LOCATIONS)[["hospital", "lat", "lon"]]
    missing = sorted(set(table["hospital"]) - set(places["hospital"]))
    if missing:
        print(f"  warning: no row in hospital_locations.csv for {missing}; add them to put them on the map")
    table = table.merge(places, on="hospital", how="left")
    return table.astype(object).where(table.notna(), None)    # NaN is not valid JSON; None becomes null


def build_hospitals(day):
    sites = load(day, "sites")
    unmatched = sites["hospital"].str.startswith("Other: ")
    table = add_locations(hospital_counts(sites))
    return {
        "snapshot_date": day,
        "base": {
            "trials_in_barcelona": int(load(day, "trials")["IDENTIFICADOR"].nunique()),
            "trial_hospital_pairs": len(sites),
            "pairs_without_a_matched_hospital": int(unmatched.sum()),
            "hospitals": int(sites.loc[~unmatched, "hospital"].nunique()),
            "hospitals_on_map": int(table["lat"].notna().sum()),
        },
        "hospitals": table.to_dict(orient="records"),
    }


def build_hospitals_by_day(days):
    rows = []
    for day in days:
        table = hospital_counts(load(day, "sites"))
        table.insert(0, "snapshot_date", day)
        rows.append(table)
    return {"days": days, "rows": pd.concat(rows).to_dict(orient="records")}


def build_new(days):
    """Trials in the latest day that were not in the latest earlier day.
    The earlier day is whichever day exists before it, not 'yesterday': a day can be missing."""
    latest = days[-1]
    if len(days) < 2:
        return {"snapshot_date": latest, "compared_with": None, "new_trials": [], "gone_trials": 0}
    before = days[-2]
    now_ids = set(load(latest, "trials")["IDENTIFICADOR"])
    then_ids = set(load(before, "trials")["IDENTIFICADOR"])
    new_ids = now_ids - then_ids

    trials = load(latest, "trials").set_index("IDENTIFICADOR")
    sponsors = load(latest, "sponsors").set_index("IDENTIFICADOR")
    sites = load(latest, "sites")
    new = []
    for tid in sorted(new_ids):
        here = sites[sites["IDENTIFICADOR"] == tid]
        new.append({
            "id": tid,
            "title": str(trials.at[tid, "TITULO PÚBLICO"]).strip(),
            "area": area(trials.at[tid, "ÁREA TERAPÉUTICA"]),
            "sponsor": sponsors.at[tid, "sponsor"] if tid in sponsors.index else None,
            "sponsor_type": sponsors.at[tid, "TIPO PROMOTOR"] if tid in sponsors.index else None,
            "hospitals": [{"hospital": h, "status": STATUS_KEYS.get(s, s)}
                          for h, s in zip(here["hospital"], here["ESTADO"])],
        })
    return {
        "snapshot_date": latest,
        "compared_with": before,
        "base": {"trials_now": len(now_ids), "trials_before": len(then_ids)},
        "new_trials": new,
        "gone_trials": len(then_ids - now_ids),
    }


def build_sponsors(day):
    sponsors = load(day, "sponsors")
    types = rules.sponsor_types(sponsors)                       # rule 9
    table = (sponsors.groupby("sponsor")
                     .agg(trials=("IDENTIFICADOR", "nunique"),
                          country=("PAIS", lambda s: s.mode()[0] if s.notna().any() else None))
                     .join(types.rename("type"))
                     .reset_index()
                     .sort_values(["trials", "sponsor"], ascending=[False, True])   # ties by name: same order everywhere
                     .reset_index(drop=True))
    table["based"] = table["country"].map(lambda c: "Spain" if c == "Spain" else "Abroad")
    return {
        "snapshot_date": day,
        "base": {"trials": int(sponsors["IDENTIFICADOR"].nunique()),
                 "sponsors": int(sponsors["sponsor"].nunique())},
        "sponsors": table[["sponsor", "trials", "type", "country", "based"]].to_dict(orient="records"),
    }


def build_sponsor_hospitals(day):
    """One row per sponsor and hospital: that sponsor's trials there, by site status.
    REec gives one sponsor per trial, so each trial and hospital pair lands in exactly one row."""
    sites = load(day, "sites")
    sites = sites[~sites["hospital"].str.startswith("Other: ")]
    pairs = sites.merge(load(day, "sponsors")[["IDENTIFICADOR", "sponsor"]], on="IDENTIFICADOR", how="left")
    table = (pairs.pivot_table(index=["sponsor", "hospital"], columns="ESTADO", values="IDENTIFICADOR",
                               aggfunc="nunique", fill_value=0)
                  .rename(columns=STATUS_KEYS))
    for col in STATUS_KEYS.values():
        if col not in table:
            table[col] = 0
    table = table[list(STATUS_KEYS.values())]
    table["total"] = table.sum(axis=1)
    table = (table.reset_index()
                  .sort_values(["sponsor", "total", "hospital"], ascending=[True, False, True])
                  .reset_index(drop=True))
    return {
        "snapshot_date": day,
        "base": {"trial_hospital_pairs": len(pairs),
                 "pairs_without_a_sponsor": int(pairs["sponsor"].isna().sum()),
                 "sponsors": int(pairs["sponsor"].nunique())},
        "rows": table.to_dict(orient="records"),
    }


def write(name, data):
    GOLD.mkdir(parents=True, exist_ok=True)
    with open(GOLD / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, default=int)


def main():
    days = sorted(d.name for d in SILVER.glob("????-??-??"))
    latest = days[-1]

    hospitals = build_hospitals(latest)
    by_day = build_hospitals_by_day(days)
    new = build_new(days)
    sponsors = build_sponsors(latest)
    sponsor_hospitals = build_sponsor_hospitals(latest)

    write("hospitals", hospitals)
    write("hospitals_by_day", by_day)
    write("new", new)
    write("sponsors", sponsors)
    write("sponsor_hospitals", sponsor_hospitals)

    top = hospitals["hospitals"][0]
    print(f"Gold {latest} (from {len(days)} silver days)")
    print(f"  hospitals.json: {len(hospitals['hospitals'])} hospitals; top {top['hospital']} "
          f"{top['total']} trials ({top['not_started']} not started)")
    print(f"  hospitals_by_day.json: {len(by_day['rows'])} rows")
    print(f"  new.json: {len(new['new_trials'])} new, {new['gone_trials']} gone since {new['compared_with']}")
    print(f"  sponsors.json: {len(sponsors['sponsors'])} sponsors; top {sponsors['sponsors'][0]['sponsor']} "
          f"{sponsors['sponsors'][0]['trials']} trials")
    print(f"  sponsor_hospitals.json: {len(sponsor_hospitals['rows'])} rows, "
          f"{sponsor_hospitals['base']['pairs_without_a_sponsor']} pairs without a sponsor")


if __name__ == "__main__":
    main()
