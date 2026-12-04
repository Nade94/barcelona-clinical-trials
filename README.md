# Barcelona Clinical Trials

Which hospitals in Barcelona province run active clinical trials, and which companies are behind them?

This project answers that from official public registers, so anyone looking for work in clinical research in Barcelona can see where trials happen, who sponsors them, and where new ones are just starting.

## Questions it answers

- Which hospitals run the most active trials?
- Which companies are involved: the sponsor, and other organisations named in the trial record (for example central laboratories)?
- Is each trial still recruiting, and at which hospitals is it not started yet?

## Scope

- **Area:** Barcelona province
- **Trials:** interventional drug trials that are active (not yet recruiting at a site, recruiting, or active but no longer recruiting)
- **Organisations only.** No names or contact details of people are stored or shown.

## Data sources

| Source | What it provides |
|---|---|
| [REec](https://reec.aemps.es), Spanish Clinical Studies Registry (AEMPS) | Which trials run at which hospital, status per hospital, sponsor type |
| [EU CTIS public register](https://euclinicaltrials.eu) (EMA) | Trial details (phase, condition, product, dates) and organisations named in each trial |

Trials are linked across registers by their EU trial number.

## First look (1 Dec 2026)

From the REec registry, 1 December 2026:

- 1,542 trials registered as recruiting in Spain list at least one hospital in Barcelona province.
- 784 of them have a Barcelona hospital where the trial has not started yet: sites setting up new studies.
- 1,234 of the 1,542 have a commercial sponsor.

Hospital names in REec come in many spellings. The 237 site names in Barcelona province match 75 hospitals.

## Where trials are about to start

![Top 10 Barcelona hospitals by trials not started yet](figures/01_not_started_top10.png)

Vall d'Hebron leads with 332 trials that have not started yet at the hospital. I show these trials because a trial about to start at a hospital is about to need people, and that matters to anyone looking for work in clinical research. At Sant Joan de Déu and Parc Taulí, around half of the trials have not started yet.

## Data and code

- [`notebooks/01_hospitals.ipynb`](notebooks/01_hospitals.ipynb): loading the data, matching hospital names, the chart
- [`data/reec_centros_20261201.csv`](data/reec_centros_20261201.csv): one row per trial and site, with site status. The department column is left out because it is free text and some entries are personal emails. The full export is not published because it names contact persons.

Source: AEMPS, REec. Data as of 1 Dec 2026.

## Status

Work in progress. Hospital names are cleaned (notebook 01). Next: the companies behind the trials, starting with sponsors.

## Author

Nade Cvetanovska, data analyst with veterinary domain expertise · [GitHub](https://github.com/Nade94)
