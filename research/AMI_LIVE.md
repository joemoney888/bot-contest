# Ami-Live: the fork plan (design only, nothing here trades)

Idea: Ami stays the researcher. Ami-Live is a separate, isolated copy of the pipeline that adds a **manager** and a **stay-out gate**, so that if a strategy ever earns real money it can run itself. Paper only until every gate below is met. It must never share accounts, logs or concurrency groups with BF, BFG or the contest bots.

## Parts
1. **Researcher (exists):** walk-forward search over all templates x all markets, with searchable break-even/trailing management (commit c198fd37).
2. **Stay-out gate (to build):** each strategy keeps running as a shadow (simulated) series. It is allowed to trade only while its rolling mean R over the last N completed shadow trades is above a threshold AND the cost ratio (expected move / spread) is above a minimum. When the shadow series turns bad it goes flat; it re-enables only after the shadow recovers. Everything uses completed trades only (no look-ahead). Key metric: % of days at or above 0R, and worst drawdown, not trade count.
3. **Manager (to build):** per open trade rules from the searched genome (break-even, trail, time stop). Extra rules only get added if they win in forward paper, because on random settings they did not change average R.
4. **Portfolio cap:** max open risk, max trades/day, daily loss stop (also needed for Upcomers rules).
5. **Promotion ladder:** paper forward > 100 trades with positive mean R and t > 2 after costs > demo account for 4 weeks matching paper within cost error > only then a human decides about anything live. Ami never promotes itself.

## Data and timing
- Bar history is fetched in cycles from the demo feed; research results do not depend on the clock time of a fetch, because the bars are the same whenever they are downloaded. An always-on feed would NOT raise R in research.
- It matters only for live execution: reacting within a bar, avoiding stale quotes and weekend gaps, and logging real spreads at the moment of entry. For that the live version needs a tick/quote stream and its own process, not the hourly self-dispatching GitHub chain.
- The real limits on R are cost per trade and only ~12 weeks of history, not the schedule.
