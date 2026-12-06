# Registration: does negative SPX dealer gamma go with bigger next-day moves, beyond what recent volatility already says?

Status: REGISTERED, NOT RUN (6 Dec 2026). Written before any of this data has been analysed. Research only. This is an association study, NOT a trading rule: nothing here creates a strategy, a template or a bot change.
Data: Tradytics `/options/exposure/history?symbol=SPX` (daily date, close, net_delta, net_gamma_usd; about 18 months from 2025-06-05). Fetched inside the workflow with the repository secret; raw data is not stored or committed.
Model behind the series (from the provider): dealers hold the other side of the last 66 sessions of aggressive flow (buys at or above the ask make dealers short; sells at or below the bid make dealers long), Black-Scholes-Merton Greeks from each contract's last IV. A modelled sign, not an observed inventory.
Known weakness, stated before the run: it is NOT verified that the daily history is point-in-time (days before 6 Nov 2026 were probably rebuilt from the flow archive). A positive result is therefore "retrospective, look-ahead not excluded" and can only be confirmed by the forward logger (`research/options_log.py`, first-seen history file).
Prior that the frozen rule passes: about 25% (negative-gamma days are widely reported to be more volatile, but volatility clustering already explains much of it).
N cost: +1 (single primary test). Ledger entry in the index repo continuity file: 941,570 (from 941,569). Because this is an association study and not a trading rule, passing does not count as an edge.

## Definitions (frozen)
- Observations: consecutive rows of the history in date order. A return is r_t = ln(close_t / close_prev) x 100 only when the previous row is at most 5 calendar days earlier.
- G_t = net_gamma_usd on day t (end-of-day value, used for day t+1 only).
- neg_t = 1 if G_t < 0 else 0.
- v_t = mean of |r| over the 20 returns ending on day t (needs 20 returns).
- y_t = |r_{t+1}| (next day's absolute return, %).
- Sample: every day t with v_t defined and a valid next-day return. No days dropped for any other reason.

## Primary test (frozen)
OLS y_t = a + b * v_t + c * neg_t + e_t. Parameter of interest: c (extra next-day absolute move, in percentage points, on negative-gamma days). Standard errors: Newey-West, 5 lags, one-sided test of c > 0.
PASS only if ALL hold: (a) one-sided NW t(c) >= 2.0; (b) c >= 0.10 x mean(y); (c) c > 0 in BOTH halves of the sample (split at the median date, same model fitted in each half); (d) c exceeds the 97.5th percentile of 1,000 circular-shift nulls (neg_t series rotated by a random offset of at least 10 days, model refitted; this keeps the autocorrelation of both series).
Anything else: CLOSED in writing.

## Reporting (descriptive only, no decisions)
Number of days, share of negative-gamma days, mean y on negative versus positive days, the coefficient b and R-squared, Spearman correlation of G_t with y_t, the same model with the sign replaced by the quartile of G_t, and the first/last dates. Honest note on overlap: 20-day windows and gamma regimes persist, so the effective sample is far smaller than the number of days.

## Runner
`research/options_gex_study.py` and the manual run-once workflow `.github/workflows/research-options-gex-study.yml` (refuses to run again if `research/out/options_gex_study.json` exists). Unit tests in `research/tests/test_options_gex_study.py`. Tested on synthetic data only before the real run.
