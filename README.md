# Barcelona Clinical Trials

Which hospitals in Barcelona province are about to start clinical trials, and which companies are behind them?

**Live map:** [Where clinical trials are about to start in Barcelona](https://nade94.github.io/posts/barcelona-trials-atlas/)

A trial about to start at a hospital is about to need people: study coordinators, data managers, research nurses, monitors. This project turns Spain's public trials register into a map anyone looking for work in clinical research in Barcelona can use. It updates itself every morning.

## What the map shows

- Every hospital in Barcelona province with active drug trials, sized by trials, split into **not started yet** and **active**
- Click a hospital for its trial list: sponsor, therapeutic area, status, and a link to the trial in the register
- Pick a company or a therapeutic area to see where its trials run
- **New in Barcelona:** trials and hospitals added in the last 7 days

## How it updates

Every day at 07:17 (Barcelona time) a GitHub Action downloads the register and rebuilds the data in three layers:

| Layer | Script | What it does |
|---|---|---|
| Bronze | `scripts/ingest.py` | Downloads REec's export of recruiting trials in Barcelona province and saves it as it comes, one folder per day. Columns with personal contact details are dropped before anything is written. |
| Silver | `scripts/clean.py` | Cleans each day with the rules in `scripts/rules.py`: matches the many spellings of site names to their hospitals, gives each sponsor one clean name. The run stops if fewer than 95% of trial and hospital pairs match a hospital. |
| Gold | `scripts/gold.py` | Builds the small JSON files the map reads (`data/gold/`). |

The cleaning rules were worked out in the notebooks first and moved into `rules.py` unchanged, so the notebooks and the pipeline share one set of rules. `scripts/check_rules.py` checks that they still give the notebooks' numbers.

The run is started by [cron-job.org](https://cron-job.org) through GitHub's API, because GitHub's own scheduler never fired for this repository.

## First analysis (23 Dec 2026)

The notebooks look at one day, 23 December 2026, so these numbers stay fixed while the map updates every morning.

### Where trials are about to start

![Top 10 Barcelona hospitals by trials not started yet](figures/01_not_started_top10.png)

Vall d'Hebron led with 305 trials not started yet at the hospital. At Sant Joan de Déu and Parc Taulí, around half of the trials had not started yet.

### Who sponsors the trials

80% of the 1,547 trials had a commercial sponsor, and 95% of those trials had a sponsor based abroad. The register doesn't show which of these companies have a team in Barcelona. Non commercial sponsors are often local institutes, so this chart shows the ones with 5 or more trials.

![Non commercial sponsors with 5 or more trials, Spain vs abroad](figures/02_noncommercial_sponsors.png)

Four Barcelona research institutes led the non commercial sponsors: Sant Pau, Clínic (FRCB-IDIBAPS), VHIR and Hospital del Mar. Together they sponsored 59 of the 304 non commercial trials (19%). An institute that sponsors its own trial often runs it locally and hires the coordinators, data managers and research staff for it.

## Limits

- **It counts trials, not jobs.** A big ring means more studies, not an open vacancy.
- **One company per trial:** the main sponsor as REec lists it. CROs running trials for sponsors are not shown yet.
- **The status is only as current as the register.** Most sites marked not started have no date in REec, so the map can't say how long a trial has been waiting.
- **REec keeps no history.** The record starts on 1 Dec 2026 (downloaded by hand) and runs daily from 14 Dec.
- **Organisations only.** No names or contact details of people are stored or shown.

## Coming next

- Trial details from the [EU CTIS register](https://euclinicaltrials.eu) (phase, product, dates), linked by EU trial number
- CROs and co-sponsors as an extra layer on the company picker
- Trends over time, once a few months of daily data exist

## Data and code

- [`notebooks/01_hospitals.ipynb`](notebooks/01_hospitals.ipynb): loading the data, matching hospital names, the first chart
- [`notebooks/02_sponsors.ipynb`](notebooks/02_sponsors.ipynb): commercial vs non commercial, sponsor name matching, both charts
- `scripts/`: the daily pipeline (above)
- `data/bronze/`, `data/silver/`, `data/gold/`: every day's data, layer by layer
- `data/reference/hospital_locations.csv`: where each hospital is, with the source of each location

Source: [REec](https://reec.aemps.es) (Registro Español de Estudios Clínicos), [AEMPS](https://www.aemps.gob.es). Map boundaries: © [ICGC](https://www.icgc.cat), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
