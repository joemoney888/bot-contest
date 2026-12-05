idea: trapped_seller_sweep_reclaim (price-only version)
source: G7FX sales webinar "Full recording" @ 22:00-25:00 (trapped sellers, pain points), 29:00-42:00 (one narrated live S&P 500 trade); reviews by GPT and GLM, 2026-12-05
instruments: any liquid market (webinar shows S&P 500; says "any market")
timeframe: not stated. Test on M15
entry: LONG when an M15 bar sweeps the prior UTC day low by <= 0.10 ATR(14) and closes >= prior-day low + 0.10 ATR (variant R: next open; variant B: first later bar closing above the setup bar high, within 16 bars). Mirror for shorts at the prior-day high. Entries 07:00-16:45 UTC.
stop: setup bar low - 0.15 ATR
target/exit: +1.0 ATR or 16 bars
filters: cost <= 0.20 R, skip day if prior-day range > 2.5 ATR(20, D1), max 1 trade per side per day
missing: the webinar gives NO numbers (no pain-point definition, stop size, target, size threshold for "concentration of sellers"). All numbers above are GLM's pre-registered choice, not the presenter's. The order-flow part (executed delta, DOM imbalance) cannot be tested: stored data has no trade prints and broker FX depth is not the market.
status: NOT CODED. Measured on the stored data (90 instruments, ~84 days): 658 long and 756 short setup events before the cost filter and before the one-position rule. Events cluster by day across correlated markets, so the effective sample is much smaller. Holdout (last 20%) holds roughly 130 events per side, fewer after the cost gate, so GLM's n >= 80 per config bar is likely to fail on sample size, not on edge.
