# Contest runner (library, no strategies yet)
Account picking, order safety, sizing and R scoring for the three-LLM demo bot contest. Demo money only. Nothing here reads or stores a secret: tokens come from environment variables (GitHub secrets).

| File | What it does |
|---|---|
| `contest_config.py` | Constants (1R = GBP 500, daily stop -3R, kill -15R, label pattern, slot symbols) and the config loader. Only the last 4 digits of each account are stored. |
| `safety.py` | Picks the LLM's account by its 4 digits; refuses live, missing, duplicate or non-FxPro accounts; refuses an order whose label does not belong to the account's LLM or whose slot does not match the symbol. |
| `sizing.py` | GBP value per price move, lots rounded DOWN to 0.01 (None if below minimum), Open API volume, relative stop distance. |
| `orders.py` | Builds market orders with relative stop/target (absolute levels are not accepted on market orders). `send` is a DRY RUN unless `CONTEST_LIVE=1`. |
| `scoring.py` | Net R per closed position from account deals, grouped by label; daily stop and kill-switch tests; standings and slot points. |
| `fetch_deals.py` | Read-only: downloads closed deals per account to `logs/deals_<LLM>.json`. |
| `report.py` | Prints the standings table. |

Unit conventions taken from Spotware's Open API docs: volume in 1/100 of a unit, relative stop/target in 1/100000 of a price unit, money scaled by `moneyDigits`, timestamps in ms. Two items are from memory and must be checked before the first live order: enum values (market order = 1, buy = 1, sell = 2) and how commission is reported on closing deals (the scorer counts commission from every deal of a position and ignores the closing detail's commission, to avoid double counting).
Live trading is off by default. The workflows `runner-tests` (on every push) and `contest-report` (manual: downloads deals and prints standings) need no trading permission.
