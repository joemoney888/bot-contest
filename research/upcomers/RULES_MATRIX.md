# Upcomers instant CFD rules matrix (checked 2026-12-02)
Source of truth: `rules/2026-12-02.json`. "?" = not stated in the article (UNKNOWN).

| Rule | Oracle | Vanguard | Apex 3% | Apex 4% |
|--|--|--|--|--|
| Profit target / phases | none | none | none | none |
| Daily drawdown | 4% of higher of balance/equity at 00:00 UTC | 4% of higher of balance/equity at 00:00 UTC | 2% of initial | 3% of initial |
| Overall loss | 5% trailing equity, locks at initial (confirmed by support) | 8% trailing equity, locks at initial (7% if bought before 2 Nov 2026) | 3% trailing, locks at initial | 4% trailing, locks at initial |
| Single-trade loss cap | 2% incl. slippage | 2% of initial | 1.5% | 1.5% |
| Best-day rule | 20%, soft (delays payout) | 20%, soft | none | none |
| Qualifying days (each +0.5% realized) | 5 | 5 (6 if bought before 26 Oct) | 4 | 7 |
| Payout min profit | 1% | 1% | 3% | 3% |
| Payout timing | anytime | ? | every 14 days | every 14 days |
| Platforms | ? | ? | MT5, cTrader, TradeLocker, Match-Trader | same |
| Other | | | 30 days inactivity closes account | same |

Support reply 2 Dec confirms: bots allowed on all three, 2-minute minimum applies to SL/TP exits too, no free trial, public read-only MT5 account for specs.

Common: reset 00:00 UTC; trades under 2 minutes prohibited (even occasionally); hyperactive above 200 trades or 2,000 server messages a day; martingale, grid, hedging (even same account), latency/arbitrage, one-sided persistent exposure, emulators and news straddling prohibited; news trading and weekend holding allowed; leverage 1:125 FX, 1:60 indices, 1:50 metals, 1:30 energies/shares/crypto.

Sources: [Oracle](https://help.upcomers.com/en/articles/13649871-oracle-instant-funding-cfd-complete-rules-overview), [Vanguard](https://help.upcomers.com/en/articles/12959391-vanguard-cfd-instant-funding-program), [Apex](https://help.upcomers.com/en/articles/18315964-apex-instant-funding-cfd-perpetuals-complete-rules-overview), [Prohibited strategies](https://intercom.help/upcomers/en/articles/8703143-what-trading-strategies-are-prohibited-at-upcomers).
