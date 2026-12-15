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
- 712 of them have a Barcelona hospital where the trial has not started yet: sites setting up new studies.
- 1,234 of the 1,542 have a commercial sponsor.

Hospital names in REec come in many spellings. The 237 site names in Barcelona province become 75 sites: 35 hospitals and centres matched by name rules, and 40 smaller sites kept under their own names (2.7% of trial and hospital pairs).

## Where trials are about to start

![Top 10 Barcelona hospitals by trials not started yet](figures/01_not_started_top10.png)

Vall d'Hebron leads with 332 trials that have not started yet at the hospital. I show these trials because a trial about to start at a hospital is about to need people, and that matters to anyone looking for work in clinical research. At Sant Joan de Déu and Parc Taulí, around half of the trials have not started yet.

## Who sponsors the trials

80% of the 1,542 trials have a commercial sponsor, and 94% of those sponsors are based abroad. 13 of the top 15 sponsors are pharmaceutical companies, together behind 36% of all trials. A company abroad rarely hires in Barcelona for its trial, so this chart shows the non commercial sponsors with 5 or more trials.

![Non commercial sponsors with 5 or more trials, Spain vs abroad](figures/02_noncommercial_sponsors.png)

Six Barcelona research institutes lead the non commercial sponsors: Sant Pau, Clínic (FRCB-IDIBAPS), VHIR, Hospital del Mar, VHIO and Bellvitge (IDIBELL). Together they sponsor 79 of the 308 non commercial trials (26%). Only 2 of the 11 sponsors shown are based abroad. For a job seeker this matters more than the pharma ranking: an institute that sponsors its own trial often runs it locally and hires the coordinators, data managers and research staff for it.

## Data and code

- [`notebooks/01_hospitals.ipynb`](notebooks/01_hospitals.ipynb): loading the data, matching hospital names, the chart
- [`notebooks/02_sponsors.ipynb`](notebooks/02_sponsors.ipynb): commercial vs non commercial, sponsor name matching (599 names to 579 sponsors), both charts
- [`data/reec_centros_20261201.csv`](data/reec_centros_20261201.csv): one row per trial and site, with site status. The department column is left out because it is free text and some entries are personal emails. The full export is not published because it names contact persons.

Source: AEMPS, REec. Data as of 1 Dec 2026.

## Status

Work in progress. Hospital names cleaned (notebook 01), sponsors (notebook 02). Next: the other organisations named in each trial, such as central laboratories and CROs, from CTIS.

## Author

Nade Cvetanovska, data analyst with veterinary domain expertise · [GitHub](https://github.com/Nade94)
