# SPX dealer gamma vs next-day absolute move (run once)

Spec: research/options/GEX_DAILY_STUDY_REGISTRATION.md. 357 days, 2025-07-07 to 2026-12-03.

**CLOSED: did not meet the frozen rule**

| item | value |
|---|---|
| share of negative-gamma days | 55% |
| mean next-day abs move, neg / pos gamma | 0.630 / 0.635 % |
| extra move on negative-gamma days (c), after prior volatility | +0.017 pp (NW t 0.23) |
| c in first / second half | -0.219 / +0.230 |
| null 97.5th percentile of c | +0.122 |
| prior-volatility coefficient, R-squared | 0.544, 0.029 |
| Spearman(G, next-day abs move) | +0.074 |
| mean abs move by gamma quartile (low to high) | 0.544, 0.748, 0.627, 0.611 |

Rules: a_t_ge_2.0=False, b_c_ge_10pct_of_mean_y=False, c_positive_in_both_halves=False, d_above_null_p975=False

Caveat: retrospective; the daily history is not verified point-in-time (look-ahead not excluded); association, not a trading rule
