"""Gold: the small tables the interactive post reads, rebuilt from silver on every run.

    data/gold/hospitals.json         latest day: trials per hospital, by site status, with lat and lon
    data/gold/hospitals_by_day.json  the same counts for every day (for trends)
    data/gold/new.json               last 7 days: new trials, and hospitals joining listed trials
    data/gold/sponsors.json          latest day: trials per sponsor, type and country
    data/gold/sponsor_hospitals.json latest day: trials per sponsor and hospital, by site status (the map's company picker)
    data/gold/hospital_trials.json   latest day: each hospital's open trials, in list order (click a hospital)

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


def open_trial_ids(sites):
    """Trials with at least one Barcelona site not finished (not started or active).
    Scope decision 1 Dec, applied to the post 17 Dec: finished sites are not relevant for a job seeker."""
    return set(sites.loc[sites["ESTADO"] != "Finalizado", "IDENTIFICADOR"])


# REec areas are top level MeSH categories; the code in brackets is the key, so a comma
# inside a Spanish name can't split it. English names follow MeSH, shortened for the post.
AREAS_EN = {
    "C01": "Bacterial and fungal infections", "C02": "Viral infections", "C04": "Cancer",
    "C05": "Musculoskeletal diseases", "C06": "Digestive diseases", "C08": "Respiratory diseases",
    "C09": "Ear, nose and throat", "C10": "Nervous system diseases", "C11": "Eye diseases",
    "C12": "Male urology", "C13": "Female urology, gynaecology and pregnancy",
    "C14": "Cardiovascular diseases", "C15": "Blood diseases",
    "C16": "Congenital, hereditary and neonatal diseases", "C17": "Skin and connective tissue",
    "C18": "Nutritional and metabolic diseases", "C19": "Endocrine diseases",
    "C20": "Immune system diseases", "C21": "Injuries, poisoning and occupational health",
    "C23": "Signs and symptoms", "E01": "Diagnosis", "E02": "Therapeutics",
    "E03": "Anaesthesia and analgesia", "E04": "Surgical procedures", "E05": "Research techniques",
    "F01": "Behaviour", "F02": "Psychological processes", "F03": "Mental disorders",
    "G02": "Chemical phenomena", "G03": "Metabolism", "G05": "Genetic phenomena",
    "G07": "Physiological processes", "G08": "Reproductive physiology",
    "G10": "Digestive and oral physiology", "G11": "Musculoskeletal and neural physiology",
    "G12": "Immune system physiology", "G13": "Integumentary physiology", "G14": "Eye physiology",
    "N01": "Population characteristics", "N06": "Environment and public health",
}


def areas(raw):
    """'Enfermedades [C] - Cáncer [C04] , Enfermedades [C] - Tracto respiratorio [C08] '
    -> ['Cancer', 'Respiratory diseases']. Every area kept, in REec's order.
    'Not possible to specify' has no code and is dropped; an unknown code shows as the code."""
    if pd.isna(raw):
        return []
    codes = re.findall(r"\[([A-Z]\d{2})\]", str(raw))
    return list(dict.fromkeys(AREAS_EN.get(c, c) for c in codes))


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
            "open_trials": len(open_trial_ids(sites)),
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


WINDOW_DAYS = 7     # "New in Barcelona" covers the last 7 calendar days
MAX_GAP_DAYS = 7    # a comparison across a longer gap (e.g. 1 Dec backfill -> 14 Dec) is skipped


def build_new(days):
    """What is new in the last WINDOW_DAYS days, counted in trial × hospital pairs
    (decision 16 Dec: a new site means new site staff). Two lists:
      new_trials         trials not listed at all before, with all their hospitals today
      hospitals_joining  a hospital added to a trial that was already listed
    Each download in the window is compared with the latest earlier download (not 'yesterday':
    a day can be missing). A pair shows once, at the day it first appeared, and only if it is
    still there today; statuses are today's."""
    latest = days[-1]
    cutoff = (pd.Timestamp(latest) - pd.Timedelta(days=WINDOW_DAYS - 1)).strftime("%Y-%m-%d")
    sites = load(latest, "sites")
    trials = load(latest, "trials").set_index("IDENTIFICADOR")
    sponsors = load(latest, "sponsors").set_index("IDENTIFICADOR")
    now_pairs = set(zip(sites["IDENTIFICADOR"], sites["hospital"]))
    status = {(t, h): STATUS_KEYS.get(s, s)
              for t, h, s in zip(sites["IDENTIFICADOR"], sites["hospital"], sites["ESTADO"])}

    found = {}            # pair -> (day it first appeared, kind)
    before_join = {}      # pair -> the hospitals that had its trial on the download before
    compared, skipped = [], []
    for prev, day in zip(days, days[1:]):
        if day < cutoff:
            continue
        if (pd.Timestamp(day) - pd.Timestamp(prev)).days > MAX_GAP_DAYS:
            skipped.append([prev, day])
            continue
        compared.append([prev, day])
        then = load(prev, "sites")
        then_pairs = set(zip(then["IDENTIFICADOR"], then["hospital"]))
        then_ids = set(then["IDENTIFICADOR"])
        day_pairs = set(zip(load(day, "sites")["IDENTIFICADOR"], load(day, "sites")["hospital"]))
        for pair in sorted((day_pairs - then_pairs) & now_pairs):
            if pair in found:
                continue
            kind = "joining" if pair[0] in then_ids else "new_trial"
            found[pair] = (day, kind)
            before_join[pair] = {h for t, h in then_pairs if t == pair[0]}

    def about(tid):
        """The trial facts every row shows."""
        return {
            "id": tid,
            "areas": areas(trials.at[tid, "ÁREA TERAPÉUTICA"]),
            "sponsor": sponsors.at[tid, "sponsor"] if tid in sponsors.index else None,
            "sponsor_type": sponsors.at[tid, "TIPO PROMOTOR"] if tid in sponsors.index else None,
            "title_es": str(trials.at[tid, "TITULO PÚBLICO"]).strip(),
        }

    # a new trial is one row, dated when it first appeared; hospitals that join it later in the
    # window are already in its hospital list, so they get no row of their own
    first_seen = {}
    for (tid, _), (day, kind) in found.items():
        if kind == "new_trial":
            first_seen[tid] = min(day, first_seen.get(tid, day))
    new_trials = []
    for tid, day in first_seen.items():
        here = sorted(h for t, h in now_pairs if t == tid)
        new_trials.append({"found": day, **about(tid),
                           "hospitals": [{"hospital": h, "status": status[(tid, h)]} for h in here]})

    joining = []
    for (tid, hosp), (day, kind) in found.items():
        if kind != "joining" or tid in first_seen:
            continue
        # 'already at': hospitals that had the trial before this one joined, and still have it today
        already = sorted(h for h in before_join[(tid, hosp)] if (tid, h) in now_pairs)
        joining.append({"found": day, "hospital": hosp, "status": status[(tid, hosp)], **about(tid),
                        "already_at": [{"hospital": h, "status": status[(tid, h)]} for h in already]})

    newest_first = lambda r: (-int(r["found"].replace("-", "")), r.get("hospital", ""), r["id"])
    return {
        "snapshot_date": latest,
        "window": {"days": WINDOW_DAYS, "from": cutoff, "to": latest,
                   "compared": compared, "skipped_gaps": skipped},
        "base": {"trials_now": len(trials), "pairs_now": len(now_pairs)},
        "new_trials": sorted(new_trials, key=newest_first),
        "hospitals_joining": sorted(joining, key=newest_first),
    }


def build_sponsors(day):
    sponsors = load(day, "sponsors")
    types = rules.sponsor_types(sponsors)                       # rule 9
    sponsors["open"] = sponsors["IDENTIFICADOR"].isin(open_trial_ids(load(day, "sites")))
    table = (sponsors.groupby("sponsor")
                     .agg(trials=("IDENTIFICADOR", "nunique"),
                          open_trials=("IDENTIFICADOR", lambda ids: ids[sponsors.loc[ids.index, "open"]].nunique()),
                          country=("PAIS", lambda s: s.mode()[0] if s.notna().any() else None))
                     .join(types.rename("type"))
                     .reset_index()
                     .sort_values(["trials", "sponsor"], ascending=[False, True])   # ties by name: same order everywhere
                     .reset_index(drop=True))
    table["based"] = table["country"].map(lambda c: "Spain" if c == "Spain" else "Abroad")
    return {
        "snapshot_date": day,
        "base": {"trials": int(sponsors["IDENTIFICADOR"].nunique()),
                 "open_trials": int(sponsors.loc[sponsors["open"], "IDENTIFICADOR"].nunique()),
                 "sponsors": int(sponsors["sponsor"].nunique())},
        "sponsors": table[["sponsor", "trials", "open_trials", "type", "country", "based"]].to_dict(orient="records"),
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


FLAGS = {"ENFERMEDAD RARA": "rare_disease", "TERAPIA AVANZADA": "advanced_therapy", "INCLUYE PLACEBO": "placebo"}


def build_hospital_trials(day, new, sponsors):
    """Each hospital's open trials, for the list that opens when you click a hospital on the map.
    Only pairs that are not finished (scope rule 1 Dec). Trial facts are stored once in 'trials';
    each hospital lists [trial id, status here, new here in the last 7 days].
    Order (decision 21 Dec): not started first, then new ones, then sponsors with the most
    open trials in Barcelona, then sponsor name and trial id so every machine writes the same order."""
    sites = load(day, "sites")
    sites = sites[~sites["hospital"].str.startswith("Other: ") & (sites["ESTADO"] != "Finalizado")]
    trials = load(day, "trials").set_index("IDENTIFICADOR")
    trial_sponsor = load(day, "sponsors").set_index("IDENTIFICADOR")
    size = {r["sponsor"]: r["open_trials"] for r in sponsors["sponsors"]}

    # pairs that are new in new.json's window: every hospital of a new trial, and each hospital joining
    new_pairs = {(t["id"], h["hospital"]) for t in new["new_trials"] for h in t["hospitals"]}
    new_pairs |= {(r["id"], r["hospital"]) for r in new["hospitals_joining"]}

    facts = {}
    for tid in sorted(set(sites["IDENTIFICADOR"])):
        sponsor = trial_sponsor.at[tid, "sponsor"] if tid in trial_sponsor.index else None
        facts[tid] = {
            "sponsor": sponsor,
            "sponsor_type": trial_sponsor.at[tid, "TIPO PROMOTOR"] if tid in trial_sponsor.index else None,
            "areas": areas(trials.at[tid, "ÁREA TERAPÉUTICA"]),
            "title_es": str(trials.at[tid, "TITULO PÚBLICO"]).strip(),
            **{key: trials.at[tid, col] == "Si" for col, key in FLAGS.items()},
            "hospitals": sorted(sites.loc[sites["IDENTIFICADOR"] == tid, "hospital"]),
        }

    lists = {}
    for hosp, group in sites.groupby("hospital"):
        rows = [[tid, STATUS_KEYS[s], (tid, hosp) in new_pairs]
                for tid, s in zip(group["IDENTIFICADOR"], group["ESTADO"])]
        rows.sort(key=lambda r: (r[1] != "not_started", not r[2],
                                 -size.get(facts[r[0]]["sponsor"], 0), facts[r[0]]["sponsor"] or "", r[0]))
        lists[hosp] = rows

    return {
        "snapshot_date": day,
        "base": {"open_pairs": len(sites), "open_trials": len(facts), "hospitals": len(lists),
                 "new_window": new["window"]},
        "columns": ["id", "status", "new"],
        "trials": facts,
        "hospitals": lists,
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
    hospital_trials = build_hospital_trials(latest, new, sponsors)

    write("hospitals", hospitals)
    write("hospitals_by_day", by_day)
    write("new", new)
    write("sponsors", sponsors)
    write("sponsor_hospitals", sponsor_hospitals)
    write("hospital_trials", hospital_trials)

    top = hospitals["hospitals"][0]
    print(f"Gold {latest} (from {len(days)} silver days)")
    print(f"  hospitals.json: {len(hospitals['hospitals'])} hospitals; top {top['hospital']} "
          f"{top['total']} trials ({top['not_started']} not started)")
    print(f"  hospitals_by_day.json: {len(by_day['rows'])} rows")
    print(f"  new.json: last {new['window']['days']} days: {len(new['new_trials'])} new trials, "
          f"{len(new['hospitals_joining'])} hospitals joining; compared {new['window']['compared']}, "
          f"skipped {new['window']['skipped_gaps']}")
    print(f"  sponsors.json: {len(sponsors['sponsors'])} sponsors; top {sponsors['sponsors'][0]['sponsor']} "
          f"{sponsors['sponsors'][0]['trials']} trials")
    print(f"  sponsor_hospitals.json: {len(sponsor_hospitals['rows'])} rows, "
          f"{sponsor_hospitals['base']['pairs_without_a_sponsor']} pairs without a sponsor")
    b = hospital_trials["base"]
    print(f"  hospital_trials.json: {b['open_pairs']} open trial and hospital pairs, "
          f"{b['open_trials']} trials, {b['hospitals']} hospitals")


if __name__ == "__main__":
    main()
