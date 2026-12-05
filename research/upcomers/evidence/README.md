# Evidence: Upcomers public read-only MT5 account (exported 2026-12-02 ~18:09 UK)
`mt5_public_readonly_2026-12-02.csv` was exported with an MQL5 script from the public read-only MT5 account that Upcomers support offered for checking conditions.
Verdict: NOT usable as Upcomers funded-account evidence.
- Only 141 symbols in three folders (Forex, Metals, Indexes). No `.c` symbols, no NACUSD.c / SPCUSD.c / DJCUSD.c, no energies, crypto or US30 / NAS100 names (indices are ND100m, SP500m, GDAXIm, UK100...).
- Only 7 symbols have any quote. Their prices are stale (SP500m about 3,937 while the index traded near 7,400 on 1 Dec; EURUSD 1.119; USDJPY 144), so spreads are meaningless.
- Gold and silver show zero spread and no quote.
Use it only to note the MT5 field layout. Costs, spreads and cTrader names still need a real cTrader account or an answer from Upcomers support.

## Second export (2026-12-02 ~23:15 UK): search for all ".c" symbols in every folder
Support (Marco) named NACUSD.c, SPCUSD.c, DJCUSD.c and XAUUSD. A script that scanned every symbol name for ".c" found none. Only XAUUSD and XAGUSD matched the extra list, both with bid 0 / ask 0 (no live quote) and spread 0. So the public read-only account does not expose the Upcomers `.c` instruments to MT5 on this machine. Conclusion unchanged: no usable spec or spread evidence yet.

## Third export (2026-12-05, supplied by PM): Upcomers ".c" specs, 19 symbols
`upcomers_specs_c_2026-12-05.csv`. First file with real Upcomers symbols (NACUSD.c, SPCUSD.c, DJCUSD.c, XAUUSD all present). Gives contract size, tick value, volume step, spread (points), swap, trade_mode.
Caveats: export time and market state not recorded (file saved on a Saturday); spread is a single snapshot, not a distribution; INCUSD.c quotes 0.04/0.06 (broken); TWCUSD.c quotes 0/0; RUSS2000.c and TWCUSD.c have trade_mode 0 (trading disabled); no commission, margin, leverage or session columns; no forex, crypto or share symbols; these are CFD indices, oil and metals only. cTrader names still unverified.
