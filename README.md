# Paid for What? How NBA Salaries Track Performance

DS 325 Final Project, Fall 2026 · Gytis Gervickas · Vikramaditya Padir · Ray Zamloot

**Question:** What does the NBA pay for, and who is over- or underpaid?
**Data:** Basketball-Reference.com, 2015-16 → 2025-26, scraped by us (5,968 player-seasons).

**Findings:** teams pay mainly for role and track record (minutes, 2-season VORP), not efficiency; rookie contracts are the biggest source of underpaid production; teams that collect surplus win more, from the draft and from their own contract decisions (+1.9 wins per 10% of the cap in market-contract surplus, beyond payroll).

**Reports:** [modeling results](reports/modeling_report.md) · [EDA checkpoint](reports/EDA_checkpoint_report.md) (PDFs alongside)
**Player lookup tool:** [reports/salary_lookup.html](reports/salary_lookup.html) — download and open in a browser

## Layout

| Path | What |
|---|---|
| `src/` | scraper, parser, dataset builder, feature engineering |
| `notebooks/01–03` | data collection · EDA · feature engineering & selection |
| `notebooks/04–05` | salary model · surplus value and team wins |
| `data/raw`, `data/processed` | curated CSVs ([data dictionary](data/DATA_DICTIONARY.md)), model outputs |
| `models/` | trained salary model |
| `reports/` | reports, figures, lookup tool |

## Run

```bash
pip install -r requirements.txt
python src/download.py && python src/parse_bref.py && python src/build_dataset.py   # optional: data is committed
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
python reports/build_report.py && python reports/build_lookup.py
```

> Data: Sports Reference LLC, *Basketball-Reference.com*, https://www.basketball-reference.com/ (accessed Nov 2026).

**AI use:** Claude AI (Anthropic) was used for setting up the GitHub repository and for code edits.
