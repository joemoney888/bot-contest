# Ami: the research bot (separate from the contest, BF and BFG). See AMI.md for how to use it.

Paper-trades many instruments, searches strategy templates with walk-forward out-of-sample scoring, and logs every simulated trade.
It places NO orders and has no account. Free data only: cTrader price history from the FxPro demo feed (read-only) and Alpha Vantage's free tier.
It never imports or modifies the contest bots, the promote pipeline, or the BF/BFG repos.

- `collect.py`   instrument list + price history -> `data/`
- `backtest.py`  cost-aware simulator (R multiples)
- `templates.py` strategy template library + parameter spaces
- `search.py`    mutation/recombination search with walk-forward scoring
- `paper.py`     forward paper trader and leaderboard (`out/`)
