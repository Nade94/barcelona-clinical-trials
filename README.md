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

These are first counts before cleaning; hospital names still need matching.

## Status

Work in progress. Sources are settled; next comes cleaning hospital names, which appear in many spellings across records.

## Author

Nade Cvetanovska, data analyst with veterinary domain expertise · [GitHub](https://github.com/Nade94)
