# Paid for What? Modeling Results

DS 325 · Modeling stage · Dec 2026

**Team:** Gytis Gervickas · Vikramaditya Padir · Ray Zamloot · **Repo:** [github.com/gervickas/nba-salary-performance](https://github.com/gervickas/nba-salary-performance)

**Answer so far:** NBA teams pay mainly for **role and track record** (minutes and 2-season VORP), not efficiency. **Rookie contracts** are the biggest source of underpaid production. Teams that collect surplus value **win more**: about 2–3 extra wins per 10% of the cap, beyond what payroll buys.

## 1. Salary model

Predicts log(salary ÷ cap) from the previous season (21 features). Tuned with leave-one-season-out CV on 2016-17 → 2023-24 (2,235 player-seasons); tested **once** on 2024-25 and 2025-26 (598).

| Model | CV R² | Test R² | Avg. error | Rank corr. |
|---|---:|---:|---:|---:|
| Predict the mean | — | 0.00 | 7.7% of cap (\$11.3M) | — |
| Ridge | 0.61 | 0.69 | 3.8% (\$5.6M) | 0.86 |
| Random forest | 0.65 | 0.73 | 3.3% (\$4.8M) | 0.88 |
| **Gradient boosting** (chosen on CV) | **0.66** | **0.72** | **3.3% (\$4.9M)** | **0.88** |

<img src="figures/model_pred_vs_actual.png" width="50%">

Errors are largest for the highest-paid players: star power, contract timing and max-salary rules aren't in the stats.

**What the market pays for.** Minutes per game dominates, then 2-season VORP, experience and 2-season minutes. Pay climbs with minutes up to about 31 per game, adds little past a VORP of about 2, and peaks around 6–7 years of experience.

![](figures/model_what_market_pays_for.png)

## 2. Surplus value

**Production value** = what the model says a season's stats are worth, mapped onto that season's pay scale (90th-percentile production → 90th-percentile salary). The mapping fixes the model squeezing stars toward the middle. **Surplus** = production value − salary. Every season is valued by a model that never saw it.

<img src="figures/surplus_value_vs_pay.png" width="50%">

| Contract | Player-seasons | Avg. surplus | Share underpaid |
|---|---:|---:|---:|
| Rookie scale | 1,102 | **+\$2.9M** | 49% |
| Early career (2nd round / undrafted) | 956 | +\$0.4M | 57% |
| Veteran | 2,430 | −\$1.5M | 45% |

**2025-26:** most underpaid Deni Avdija (+\$36M), Paolo Banchero (+\$31M), Payton Pritchard (+\$30M); most overpaid Khris Middleton (−\$29M), Trae Young (−\$27M), Paul George (−\$27M).

<img src="figures/surplus_top_2026.png" width="58%">

## 3. Does surplus win games?

330 team-seasons; traded players' pay and value split by games played; injured players' salaries count as cost with zero value.

| Model of win % | R² | Wins per +10% of cap |
|---|---:|---|
| Payroll only | 0.22 | +3.0 (payroll) |
| Payroll + **pre-season surplus** | 0.30 | +2.4 (surplus), p < 0.001 |
| Payroll + realized surplus | 0.47 | +3.7 (surplus) |

![](figures/surplus_team_wins.png)

Pre-season surplus uses only information known before games are played, so it is the fair test of front-office skill. Realized surplus is stronger but partly circular, since VORP and win shares are built from team results.

## Limitations

- Box-score stats only: no defense tracking, injuries at signing, or market size.
- Max-contract rules cap what stars can earn, so their true value can exceed any salary.
- Surplus is relative to each season's pay scale (it sums to zero across the league).
- Multi-year contracts: this season's pay often reflects a deal signed years earlier.

## Deliverables

- `notebooks/04_salary_model.ipynb`, `notebooks/05_surplus_value.ipynb`
- `data/processed/player_values.csv` (every player-season), `team_values.csv`
- **Player lookup tool:** `reports/salary_lookup.html` (search any player; season leaderboards)

_AI use: Claude AI (Anthropic) was used for setting up the GitHub repository and for code edits._
