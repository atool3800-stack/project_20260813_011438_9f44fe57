# EU Tech UX Feedback — Quarterly Data (Q2 2026)

User experience feedback dataset for a **European (UK, France & Germany)** technology & internet company, covering **Q2 2026** (2026-04-01 to 2026-06-30).

## Contents (`data/`)

| File | Description |
|------|-------------|
| `eu-ux-q2.csv` | Main feedback log (CSV, 12,000 records) |
| `eu-ux-q2.json` | Same feedback log in structured JSON (reproducible, for cross-quarter comparison) |
| `data_dictionary.json` | Field definitions and supplementary explanation |

## Scope

- **Period:** 2026-04-01 to 2026-06-30 (Q2 2026)
- **Countries:** United Kingdom (UK), France (FR), Germany (DE)
- **Sources:** In-app survey, App Store / Google Play reviews, support tickets, NPS survey, social media, email
- **Platforms:** iOS App, Android App, Web, Mobile Web

## Feedback channels on GitHub

A subset of the quarterly feedback is additionally ingested as **GitHub Issues** in this repository,
geo-labelled `UK` / `FR` / `DE` and keyword-labelled with `UX`, `usability`, `interface`, `navigation`,
`accessibility`. They are retrieved through the **GitHub REST API** with `per_page` / `page` pagination
(see `scripts/fetch_issues.py`).

## Key metrics

Per record: satisfaction score (1-5), NPS score (0-10), issue type, pain point, feature request and severity.

## Analysis

Aggregation and insight analysis is performed by `scripts/analyze_eu_ux.py` and the results are synced to
the README section **Quarterly UX Insights**.
