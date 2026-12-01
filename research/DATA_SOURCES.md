# Data sources the research bot knows about

| Source | What it gives | Limits | Used for |
|--|--|--|--|
| FxPro demo feed (cTrader Open API, read-only) | ~113 quoting spot/CFD instruments: FX, metals, indices, energies; D1 ~2y, H1 and M15 ~12 weeks; spread snapshot | rate ~5 history calls/s | **Main search data** and costs |
| Alpha Vantage REST (key in secret ALPHA_VANTAGE_API_KEY) | daily bars for US ETFs (SPY, QQQ, GLD, USO, TLT, UUP...), FX/crypto/fundamentals | **free: 25 requests/day, ~1/s, last 100 daily bars** | cross-asset context (`av_feed.py`, 20 requests/day budget) |
| Alpha Vantage options | REALTIME_OPTIONS, HISTORICAL_OPTIONS | **premium only**. On this free key REALTIME_OPTIONS returns an ARTIFICIAL sample (premium endpoint) and HISTORICAL_OPTIONS is refused (probe run 1 Dec 2026). Real-time options need the 600 or 1200 requests/min plan | **not used**; the feed rejects anything flagged artificial |
| Alpha Vantage MCP server (https://mcp.alphavantage.co/) | the same Alpha Vantage data as tools for an LLM chat session | same key, same limits | for interactive research in a Claude session; the unattended bot calls the REST API directly |

Rule: no paid data. If the key is upgraded later, add options to `av_feed.py` and the search's features; until then options are out of scope.
