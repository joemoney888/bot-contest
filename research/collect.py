"""Instrument list + price history from the FxPro demo feed (read-only; no orders). Appends incrementally to research/data.
Usage: python collect.py symbols | bars D1,H1,M15 [max_symbols] | spreads"""
import asyncio, csv, gzip, io, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner"))
import bot_run as b                              # sets sys.path for the connector
import ctrader_read as c
import contest_config as k, safety
from indicators import PERIOD, PRICE_SCALE

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
BARS = os.path.join(DATA, "bars")
SYMS = os.path.join(DATA, "symbols.json")
CAT_REQ, CAT_RES = 2160, 2161
PERIOD_ID = dict(PERIOD, M1=1)
CHUNK_DAYS = {"D1": 700, "H1": 60, "M15": 14, "M5": 5}
HISTORY_DAYS = {"D1": 700, "H1": 84, "M15": 84, "M5": 0}      # ~12 weeks of intraday, ~2 years daily
ACCOUNT_LLM = "Claude"                                          # read-only use of an existing demo account for history; never trades


def safe(name):
    return "".join(ch if ch.isalnum() else "_" for ch in name)


def bar_path(name, per):
    return os.path.join(BARS, "%s_%s.csv.gz" % (safe(name), per))


def read_bars(name, per):
    p = bar_path(name, per)
    if not os.path.exists(p):
        return []
    with gzip.open(p, "rt") as f:
        return [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), int(r[5])) for r in csv.reader(f) if r and r[0] != "t"]


def merge_bars(old, new):
    """Union by timestamp, newer rows win, sorted. Rows are (t_ms, o, h, l, c, v)."""
    d = {r[0]: r for r in old}
    d.update({r[0]: r for r in new})
    return [d[t] for t in sorted(d)]


def write_bars(name, per, rows):
    os.makedirs(BARS, exist_ok=True)
    buf = io.StringIO(); w = csv.writer(buf); w.writerow(["t", "o", "h", "l", "c", "v"])
    for r in rows:
        w.writerow(r)
    with gzip.open(bar_path(name, per), "wt") as f:
        f.write(buf.getvalue())


def decode(tb):
    """Open API trendbar -> (t_ms, o, h, l, c, v). low and deltas are scaled by 1e5 (verified for the contest bots)."""
    low = tb["low"]
    return (int(tb["utcTimestampInMinutes"]) * 60000, (low + tb.get("deltaOpen", 0)) / PRICE_SCALE, (low + tb.get("deltaHigh", 0)) / PRICE_SCALE,
            low / PRICE_SCALE, (low + tb.get("deltaClose", 0)) / PRICE_SCALE, int(tb.get("volume", 0)))


import re
DATED = re.compile(r"_[FGHJKMNQUVXZ]\d\d$")      # dated futures contracts (#Cocoa_H27): expiries fragment history, so they are left out


def universe(symbols):
    """Spot/CFD instruments that are enabled and quoting; dated futures contracts excluded."""
    return [s for s in symbols if s.get("enabled", True) and "bid" in s and not DATED.search(s.get("name") or "")]


async def connect(ws):
    link = c.Link(ws)
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    aid, _ = await safety.resolve(link, c, *[os.environ[x] for x in need], ACCOUNT_LLM, k.load_config())
    return link, aid


async def list_symbols(link, aid):
    light = (await link.call(b.SYMBOLS_REQ, {"ctidTraderAccountId": aid}, b.SYMBOLS_RES)).get("symbol", [])
    cats = {}
    try:
        cr = await link.call(CAT_REQ, {"ctidTraderAccountId": aid}, CAT_RES)
        cats = {x["id"]: x.get("name") for x in cr.get("symbolCategory", [])}
    except Exception as e:
        print("category list unavailable:", type(e).__name__)
    ids = [s["symbolId"] for s in light]
    full = {}
    for i in range(0, len(ids), 20):
        r = await link.call(b.SYMBOL_BY_ID_REQ, {"ctidTraderAccountId": aid, "symbolId": ids[i:i + 20]}, b.SYMBOL_BY_ID_RES)
        full.update({s["symbolId"]: s for s in r.get("symbol", [])})
    out = []
    for s in light:
        f = full.get(s["symbolId"], {})
        out.append({"id": s["symbolId"], "name": s.get("symbolName"), "category": cats.get(s.get("symbolCategoryId"), s.get("symbolCategoryId")),
                    "enabled": s.get("enabled", True), "digits": f.get("digits"), "lotSize": f.get("lotSize"), "minVolume": f.get("minVolume"),
                    "stepVolume": f.get("stepVolume"), "swapLong": f.get("swapLong"), "swapShort": f.get("swapShort"), "commission": f.get("commission")})
    return sorted(out, key=lambda x: (str(x["category"]), x["name"] or ""))


async def snapshot_spreads(link, aid, syms, per=40):
    got = {}
    for i in range(0, len(syms), per):
        part = syms[i:i + per]
        q = await b.get_quotes(link, aid, {s["id"] for s in part}, timeout=6.0)
        for s in part:
            bid, ask = q.get(s["id"], (None, None))
            if bid and ask:
                got[s["id"]] = (bid, ask)
    return got


async def fetch_range(link, aid, sid, per, t0_ms, t1_ms):
    r = await link.call(b.GETBARS_REQ, {"ctidTraderAccountId": aid, "fromTimestamp": t0_ms, "toTimestamp": t1_ms, "period": PERIOD_ID[per], "symbolId": sid}, b.GETBARS_RES)
    return [decode(tb) for tb in r.get("trendbar", [])]


async def collect_symbol(link, aid, s, per, now_ms, budget_s):
    """Fill one symbol/period from its newest stored bar (or the history horizon) up to now. Returns number of new bars."""
    old = read_bars(s["name"], per)
    horizon = now_ms - HISTORY_DAYS[per] * 86400000
    start = old[-1][0] if old else horizon
    step = CHUNK_DAYS[per] * 86400000
    new, t = [], start
    t_end = time.time() + budget_s
    while t < now_ms and time.time() < t_end:
        new += await fetch_range(link, aid, s["id"], per, t, min(now_ms, t + step))
        t += step
        await asyncio.sleep(0.3)                  # stay under the history rate limit
    if new:
        write_bars(s["name"], per, merge_bars(old, new))
    return len(new)


async def main(argv):
    import websockets
    mode = argv[0]
    async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
        link, aid = await connect(ws)
        os.makedirs(DATA, exist_ok=True)
        if mode == "symbols":
            syms = await list_symbols(link, aid)
            sp = await snapshot_spreads(link, aid, [s for s in syms if s["enabled"]])
            try:
                old = {x["id"]: x for x in json.load(open(SYMS))["symbols"]}
            except Exception:
                old = {}
            for s in syms:
                if s["id"] in sp:
                    s["bid"], s["ask"] = sp[s["id"]]
                elif "bid" in old.get(s["id"], {}):                       # market shut: keep the last known quote so the universe does not shrink
                    s["bid"], s["ask"] = old[s["id"]]["bid"], old[s["id"]]["ask"]
            json.dump({"as_of": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "symbols": syms}, open(SYMS, "w"), indent=0)
            cats = {}
            for s in syms:
                cats[str(s["category"])] = cats.get(str(s["category"]), 0) + 1
            print("symbols=%d with_quote=%d categories=%s" % (len(syms), len(sp), json.dumps(cats)))
            return 0
        if mode == "bars":
            pers = argv[1].split(",")
            limit = int(argv[2]) if len(argv) > 2 else 10 ** 6
            syms = universe(json.load(open(SYMS))["symbols"])[:limit]
            now_ms = int(time.time() * 1000)
            t0 = time.time(); n_all = 0
            for per in pers:
                for s in syms:
                    if time.time() - t0 > 5.5 * 3600:      # job time budget
                        print("time budget reached"); return 0
                    try:
                        n_all += await collect_symbol(link, aid, s, per, now_ms, budget_s=300)
                    except Exception as e:
                        print("skip", s["name"], per, type(e).__name__, str(e)[:80])
            print("new bars", n_all)
            return 0
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
