# Barcelona Clinical Trials

Which hospitals in Barcelona province have clinical trials waiting to start, and which companies are behind them?

**Live map:** [Where clinical trials are waiting to start in Barcelona](https://nade94.github.io/posts/barcelona-trials-atlas/)

A trial getting ready to start is about to need people: study coordinators, data managers, research nurses, monitors. This project joins two public registers into a map anyone looking for work in clinical research in Barcelona can use. It updates itself every morning.

- **REec**, the Spanish register, says **where**: the hospitals in each trial.
- **CTIS**, the EU register, says **when**: the status in Spain, the approval date and the phase.

## What the map shows

- Hospitals and research sites in Barcelona province, sized by trials, split into **waiting to start** (approved in Spain, not started) and **running**
- Click a hospital for its trial list: sponsor, therapeutic area, phase, approval date, a mark on trials approved over a year ago that still haven't started, and a link to the trial in the register
- Pick a company or a therapeutic area to see where its trials run
- **New in Barcelona:** trials and hospitals added in the last 7 days

## How it updates

Every day at 07:17 (Barcelona time) a GitHub Action downloads both registers and rebuilds the data in three layers:

| Layer | Script | What it does |
|---|---|---|
| Bronze | `scripts/ingest.py`, `scripts/ingest_ctis.py` | Downloads REec's recruiting and not started trials in Barcelona province, and the CTIS list of all trials in Spain. Saves the values as they come, one folder per day. Columns with personal contact details are dropped before anything is written. |
| Silver | `scripts/clean.py` | Cleans each day with the rules in `scripts/rules.py`: matches the many spellings of site names to their hospitals, gives each sponsor one clean name, and joins the two registers on the EU trial number. If CTIS fails one day, the last good list is used. The run stops if fewer than 95% of trial and hospital pairs match a hospital. |
| Gold | `scripts/gold.py` | Builds the small JSON files the map reads (`data/gold/`). |

The cleaning rules for hospitals and sponsors were worked out in the notebooks and then moved into `rules.py`. `scripts/check_rules.py` checks that both still give the same numbers.

The run is started by [cron-job.org](https://cron-job.org) through GitHub's API, because GitHub's own scheduler never fired for this repository.

## First analysis (23 Dec 2026)

The notebooks look at the recruiting trials of one day, 23 December 2026, so these numbers stay fixed while the map updates every morning.

### Which hospitals take part in the most trials

![Top 10 Barcelona hospitals by recruiting trials](figures/01_hospitals_top10.png)

Vall d'Hebron took part in 938 of the 1,547 recruiting trials (61%), almost twice as many as Hospital Clínic (483).

### Who sponsors the trials

80% of the 1,547 trials had a commercial sponsor, and 95% of those trials had a sponsor based abroad. The register doesn't show which of these companies have a team in Barcelona. Non commercial sponsors are often local institutes, so this chart shows the ones with 5 or more trials.

![Non commercial sponsors with 5 or more trials, Spain vs abroad](figures/02_noncommercial_sponsors.png)

Four Barcelona research institutes led the non commercial sponsors: Sant Pau, Clínic (FRCB-IDIBAPS), VHIR and Hospital del Mar. Together they sponsored 59 of the 304 non commercial trials (19%). An institute that sponsors its own trial often runs it locally and hires the coordinators, data managers and research staff for it.

## Why two registers

REec has a status for each hospital, but it is often out of date. On 23 Dec 2026 it listed 727 trials as not started at one or more Barcelona hospitals. In the EU register five days later:

| Status in Spain (CTIS, 28 Dec 2026) | Trials |
|---|---|
| Started | 659 |
| Ended or halted | 41 |
| Waiting to start | 7 |
| Not in the EU list | 20 |

Most trials that really are waiting sit in a separate REec group, trials whose own status is not started. The map uses both REec groups and takes the status from CTIS. On 28 Dec 2026 it showed 307 trials waiting to start and 1,362 running.

| Hospitals with the most trials waiting | Waiting | Running |
|---|---|---|
| Vall d'Hebron | 151 | 838 |
| Hospital Clínic | 86 | 429 |
| Hospital de Sant Pau | 53 | 262 |
| Hospital de Bellvitge | 39 | 110 |
| ICO L'Hospitalet | 38 | 231 |

## Limits

- **It counts trials, not jobs.** A big ring means more studies, not an open vacancy.
- **One company per trial:** the main sponsor as REec lists it. CROs running trials for sponsors are not shown yet.
- **The status is for Spain, not for each hospital.** No register gives a reliable status per hospital. Hospitals that REec marks as finished are left out.
- **The status is only as current as CTIS**, which depends on sponsors reporting the start.
- **Some trials can't be checked:** 69 of 1,929 were not in the EU list on 28 Dec 2026. They are saved in the data but not shown.
- **REec keeps no history.** The record starts on 1 Dec 2026 (downloaded by hand) and runs daily from 14 Dec. Both registers are complete from 26 Dec, so changes over time are counted from that day.
- **Organisations only.** No names or contact details of people are stored or shown.

## Coming next

- CROs and co-sponsors as an extra layer on the company picker
- Trends over time, once a few months of daily data exist

## Data and code

- [`notebooks/01_hospitals.ipynb`](notebooks/01_hospitals.ipynb): loading the data, matching hospital names, the top 10 hospitals, and why the REec status can't be used alone
- [`notebooks/02_sponsors.ipynb`](notebooks/02_sponsors.ipynb): commercial vs non commercial, sponsor name matching, both charts
- `scripts/`: the daily pipeline (above)
- `data/bronze/`, `data/silver/`, `data/gold/`: every day's data, layer by layer
- `data/reference/hospital_locations.csv`: where each hospital is, with the source of each location

Sources: [REec](https://reec.aemps.es) (Registro Español de Estudios Clínicos), [AEMPS](https://www.aemps.gob.es), and [CTIS](https://euclinicaltrials.eu), the EU clinical trials register. Map boundaries: © [ICGC](https://www.icgc.cat), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
