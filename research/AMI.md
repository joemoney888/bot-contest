# Ami: the research bot

Ami paper-trades ~90 instruments from the FxPro demo feed, searches strategy ideas with walk-forward testing, and logs every simulated trade.
Ami places no orders and has no account. It is separate from the contest bots, BF and BFG. Code lives in `research/`.

## Using Ami
1. **It runs itself.** The `research-loop` workflow chains every cycle (new bars, 20-minute search, paper trades, leaderboard). Check it: Actions > research-loop.
2. **Read the leaderboard:** `research/out/leaderboard.md`. The forward columns (trades entered after a strategy was found) are the only clean evidence. Train/validation/holdout columns are expected to look good by chance.
3. **Review charts:** run the `research-charts` workflow, pull, then ask Claude to "review Ami's charts" (skill: research-chart-review).
4. **Feed it ideas:** put idea cards from the trading-video-review skill in `research/ideas/`. They become new templates in `research/templates.py` once someone codes them.
5. **Collect more data:** run `research-data` (what=bars, periods=D1,H1,M15) to refresh history; symbols refresh daily by themselves.
6. **Stop or pause:** write `stop` into `research/STOP` and push. The chain ends after the current cycle. Delete the file and run `research-loop` to restart.
7. **Data limits:** see `research/DATA_SOURCES.md` (Alpha Vantage free = 25 requests/day; options are premium and not used).
