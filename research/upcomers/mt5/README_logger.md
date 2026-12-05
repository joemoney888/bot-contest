# UpcomersLogger (MT5, read only)
1. MT5: File > Open Data Folder > MQL5 > Experts. Copy `UpcomersLogger.mq5` there. Open MetaEditor (F4), open it, press Compile (F7). Fix nothing; send me any error text.
2. Drag it onto any chart (Algo Trading must be on; it places no orders).
3. Leave MT5 open. Best: Mon 07:00 UK to Fri 21:00 UK, minimum 1 full weekday covering London and New York.
4. Send me both files from MQL5 > Files: `upcomers_specs_full.csv` (written once at start) and `upcomers_spreads.csv` (grows ~1 row per symbol per minute).
No login or password is written. Server-time offset is in the first row of the specs file.
