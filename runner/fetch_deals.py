"""Read-only: download the closed deals of each contest account to logs/deals_<LLM>.json (no orders).
Secrets from environment variables only. Usage: python fetch_deals.py [FROM_MS] (default: 30 Nov 2026 00:00 UTC)."""
import asyncio, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "connector"))
import ctrader_read as c
import contest_config as k
import safety

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs")
DEFAULT_FROM_MS = 1795996800000   # 30 Nov 2026 00:00 UTC


async def fetch_all(link, account_id, from_ms, to_ms, page=500):
    """Pages through ProtoOADealListReq by moving toTimestamp back while hasMore is true."""
    deals, hi = [], to_ms
    while True:
        res = await link.call(k.DEAL_LIST_REQ, {"ctidTraderAccountId": account_id, "fromTimestamp": from_ms, "toTimestamp": hi, "maxRows": page}, k.DEAL_LIST_RES)
        got = res.get("deal", [])
        deals.extend(got)
        if not res.get("hasMore") or not got:
            return deals
        hi = min(d["executionTimestamp"] for d in got) - 1


async def main():
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    if any(not os.environ.get(x) for x in need):
        print("missing secrets:", ", ".join(x for x in need if not os.environ.get(x))); return 2
    from_ms = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FROM_MS
    cfg = k.load_config()
    import websockets
    os.makedirs(OUT, exist_ok=True)
    try:
        for llm in k.LLMS:      # one connection per account: resolve() authorises the application, which can only be done once per connection
            async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
                link = c.Link(ws)
                aid, _ = await safety.resolve(link, c, *[os.environ[x] for x in need], llm, cfg)
                deals = await fetch_all(link, aid, from_ms, int(time.time() * 1000) + 60000)
                json.dump(deals, open(os.path.join(OUT, "deals_%s.json" % llm), "w"))
                print(llm, "deals:", len(deals))
        return 0
    except Exception as e:  # never include secrets in the message
        print("fetch error:", type(e).__name__, str(e)[:200]); return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
