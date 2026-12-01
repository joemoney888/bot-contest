"""Run one bot once (the scheduler calls this every 5 minutes). Stateless: everything comes from the account and the day's bars.
DRY RUN unless both `--live` and CONTEST_LIVE=1 are given. Demo accounts only (safety.resolve). Secrets from env, never printed.
Usage: python bot_run.py <label e.g. Claude-A-v1> [--live | --selfcheck]"""
import asyncio, csv, json, os, sys, time as _time
from datetime import datetime, timedelta, timezone, time
from decimal import Decimal
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "connector")); sys.path.insert(0, os.path.join(HERE, "..", "bots"))
import ctrader_read as c
import contest_config as k, safety, sizing, orders, scoring, fetch_deals
import us_calendar as cal
from indicators import PERIOD, PRICE_SCALE, bar_from_trendbar
from registry import REGISTRY

GETBARS_REQ, GETBARS_RES = 2137, 2138
SYMBOLS_REQ, SYMBOLS_RES, SYMBOL_BY_ID_REQ, SYMBOL_BY_ID_RES = 2114, 2115, 2116, 2117
SPOTS_REQ, SPOTS_RES, SPOT_EVENT = 2127, 2128, 2131
EVENTS = os.path.join(HERE, "..", "logs", "bot_events.csv")


def log_event(label, code, detail=""):
    new = not os.path.exists(EVENTS)
    os.makedirs(os.path.dirname(EVENTS), exist_ok=True)
    with open(EVENTS, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["ts_utc", "label", "code", "detail"])
        w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), label, code, detail])


def day_start_ms(now, tzname):
    tz = ZoneInfo(tzname); d = now.astimezone(tz).date()
    return int(datetime.combine(d, time(0, 0), tz).timestamp() * 1000)


def exit_deadline(open_ms, spec):
    tz = ZoneInfo(spec["exit_tz"]); opened = datetime.fromtimestamp(open_ms / 1000, timezone.utc)
    d = opened.astimezone(tz).date()
    if spec.get("exit_next_trading_day"):
        d = cal.next_trading_day(d)
    deadline = datetime.combine(d, spec["exit_time"], tz)
    if spec["max_hold"]:
        deadline = min(deadline, opened + spec["max_hold"])
    return deadline


def exit_due(open_ms, spec, now):
    return now >= exit_deadline(open_ms, spec)


QUOTE_TIMEOUT = 10.0


async def get_quotes(link, aid, symbol_ids, timeout=None):
    """Subscribe to spot prices and wait for a bid and an ask for each symbol. Returns {symbolId: (bid, ask)} or what arrived."""
    await link.call(SPOTS_REQ, {"ctidTraderAccountId": aid, "symbolId": list(symbol_ids)}, SPOTS_RES)
    seen, end = {}, _time.time() + (QUOTE_TIMEOUT if timeout is None else timeout)
    while _time.time() < end and not all(s in seen and seen[s][0] and seen[s][1] for s in symbol_ids):
        try:
            msg = json.loads(await asyncio.wait_for(link.ws.recv(), max(0.1, end - _time.time())))
        except asyncio.TimeoutError:
            break
        if msg.get("payloadType") == SPOT_EVENT:
            p = msg.get("payload", {}); cur = seen.get(p.get("symbolId"), (None, None))
            seen[p["symbolId"]] = ((p["bid"] / PRICE_SCALE) if p.get("bid") else cur[0], (p["ask"] / PRICE_SCALE) if p.get("ask") else cur[1])
    return seen


async def watch_quotes(link, seen, seconds):
    """Keep reading spot events for `seconds`, updating `seen` in place (the subscription from get_quotes stays open)."""
    end = _time.time() + seconds
    while _time.time() < end:
        try:
            msg = json.loads(await asyncio.wait_for(link.ws.recv(), max(0.01, end - _time.time())))
        except asyncio.TimeoutError:
            break
        if msg.get("payloadType") == SPOT_EVENT:
            p = msg.get("payload", {}); cur = seen.get(p.get("symbolId"), (None, None))
            seen[p["symbolId"]] = ((p["bid"] / PRICE_SCALE) if p.get("bid") else cur[0], (p["ask"] / PRICE_SCALE) if p.get("ask") else cur[1])


async def wait_for_spread(link, seen, sid, cap, interval, max_seconds):
    """STREAM wait: re-check every `interval` seconds until spread <= cap or `max_seconds` pass. Returns True if the cap was met."""
    t0 = _time.time()
    while True:
        bid, ask = seen.get(sid, (None, None))
        if bid and ask and ask - bid <= cap:
            return True
        if _time.time() - t0 >= max_seconds:
            return False
        await watch_quotes(link, seen, interval)


async def symbol_info(link, aid, names):
    light = (await link.call(SYMBOLS_REQ, {"ctidTraderAccountId": aid}, SYMBOLS_RES)).get("symbol", [])
    ids = {s["symbolName"]: s["symbolId"] for s in light if s.get("symbolName") in names}
    out = {}
    for name, sid in ids.items():
        full = (await link.call(SYMBOL_BY_ID_REQ, {"ctidTraderAccountId": aid, "symbolId": [sid]}, SYMBOL_BY_ID_RES)).get("symbol", [{}])[0]
        out[name] = {"id": sid, "lotSize": full["lotSize"], "minVolume": full["minVolume"], "stepVolume": full["stepVolume"], "digits": full.get("digits")}
    return out


async def run_bot(link, label, llm, aid, now, live=False):
    """Returns a result code string. Never raises for market conditions; raises SafetyError for unsafe setups."""
    spec = REGISTRY[label]
    owner, slot, _ = k.parse_label(label)
    if owner != llm:
        raise safety.SafetyError("bot %s does not belong to %s" % (label, llm))
    pos = (await link.call(2124, {"ctidTraderAccountId": aid}, 2125)).get("position", [])
    mine = [p for p in pos if p.get("tradeData", {}).get("label") == label]
    siblings = [p for p in pos if k.same_bot(p.get("tradeData", {}).get("label"), label)]      # any version of this LLM's slot bot
    deals = await fetch_deals.fetch_all(link, aid, fetch_deals.DEFAULT_FROM_MS, int(now.timestamp() * 1000) + 60000)
    trades = scoring.closed_trades(deals)
    killed = scoring.kill_switch_hit(trades, llm)
    for p in mine:
        if killed or exit_due(p["tradeData"].get("openTimestamp", 0), spec, now):
            w = spec.get("exit_wait")
            if w and not killed:                                          # STREAM S-C2: bounded wait for a tight spread, hard deadline at +4 minutes
                es = (await symbol_info(link, aid, {spec["symbol"]}))[spec["symbol"]]
                q = await get_quotes(link, aid, {es["id"]})
                hard = max(0.0, (exit_deadline(p["tradeData"].get("openTimestamp", 0), spec) + timedelta(minutes=4) - now).total_seconds())
                await wait_for_spread(link, q, es["id"], w["cap"], w["interval"], min(w["max"], hard))
            req = orders.build_close(aid, p["positionId"], p["tradeData"]["volume"])
            res = await orders.send(link, req, llm, spec["symbol"], llm, live)
            log_event(label, "KILL_CLOSE" if killed else "TIME_EXIT", json.dumps(res if res.get("dry_run") else "sent")[:200])
            return "KILL_CLOSE" if killed else "TIME_EXIT"
    if siblings:
        return "POSITION_OPEN"                                            # one position per bot, across versions
    if not spec.get("active", True):
        return "RETIRED_VERSION"                                          # an older version never opens new positions
    if killed:
        return "KILL_NO_ENTRY"
    if scoring.daily_stop_hit(trades, label, day_start_ms(now, "UTC")):
        return "DAILY_STOP"
    start = day_start_ms(now, spec["day_tz"])
    entries_today = sum(1 for d in deals if k.same_bot(d.get("label"), label) and not d.get("closePositionDetail") and d.get("executionTimestamp", 0) >= start)
    if entries_today >= spec["max_per_day"]:
        return "MAX_ENTRIES_TODAY"
    syms = await symbol_info(link, aid, {spec["symbol"], "GBPUSD"})
    s = syms[spec["symbol"]]
    frm = int((now - timedelta(days=spec["lookback_days"])).timestamp() * 1000)
    res = await link.call(GETBARS_REQ, {"ctidTraderAccountId": aid, "fromTimestamp": frm, "toTimestamp": int(now.timestamp() * 1000),
                                        "period": PERIOD[spec["period"]], "symbolId": s["id"]}, GETBARS_RES)
    bars = [bar_from_trendbar(tb) for tb in res.get("trendbar", [])]
    d1 = None
    if spec.get("d1_days"):
        r1 = await link.call(GETBARS_REQ, {"ctidTraderAccountId": aid, "fromTimestamp": int((now - timedelta(days=spec["d1_days"])).timestamp() * 1000),
                                           "toTimestamp": int(now.timestamp() * 1000), "period": PERIOD["D1"], "symbolId": s["id"]}, GETBARS_RES)
        d1 = [bar_from_trendbar(tb) for tb in r1.get("trendbar", [])]
    sig = spec["decide"](bars, now, entries_today, d1)
    if sig is None:
        return "NO_SIGNAL"
    q = await get_quotes(link, aid, {s["id"], syms["GBPUSD"]["id"]})
    bid, ask = q.get(s["id"], (None, None)); gb, ga = q.get(syms["GBPUSD"]["id"], (None, None))
    if not (bid and ask and gb and ga):
        log_event(label, "NO_QUOTE"); return "NO_QUOTE"
    if abs((bid + ask) / 2 / sig["trigger_close"] - 1) > 0.01:        # scale / sanity check against the trigger bar
        log_event(label, "QUOTE_SANITY_FAIL", "%s vs %s" % ((bid + ask) / 2, sig["trigger_close"])); return "QUOTE_SANITY_FAIL"
    cap = spec.get("spread_cap")
    if cap is not None and ask - bid > cap:                           # STREAM spread gate (stateless: re-checked on the next run while the trigger is fresh)
        log_event(label, "GATE_SKIP", "spread=%.5f cap=%s" % (ask - bid, cap)); return "GATE_SKIP"
    w = spec.get("entry_wait")
    if w:                                                             # STREAM S-C1: delay, never skip; enter at the deadline whatever the spread
        await wait_for_spread(link, q, s["id"], w["cap"], w["interval"], w["max"])
        bid, ask = q[s["id"]]
    fill = bid if sig["side"] == "SELL" else ask
    fin = spec["finalize"](sig, fill)
    if fin is None:
        log_event(label, "FINALIZE_SKIP"); return "FINALIZE_SKIP"
    if s.get("digits") is not None:                                   # distances must not be finer than the instrument's price precision
        fin = dict(fin)
        fin["stop_distance"] = float(sizing.round_distance(fin["stop_distance"], s["digits"]))
        if fin.get("target_distance") is not None:
            fin["target_distance"] = float(sizing.round_distance(fin["target_distance"], s["digits"]))
    if spec.get("drift_guard", True) and abs(fill - sig["trigger_close"]) > fin.get("drift_max", 0.25 * fin["stop_distance"]):
        log_event(label, "PRICE_DRIFT_SKIP"); return "PRICE_DRIFT_SKIP"
    vpp = sizing.value_per_price_gbp(s["lotSize"] // 100, "USD", (gb + ga) / 2)
    lots = sizing.lots_for_risk(fin["stop_distance"], vpp)
    vol = sizing.volume_for(lots, s["lotSize"], s["minVolume"], s["stepVolume"]) if lots else None
    if lots is None or vol is None:
        log_event(label, "SKIPPED_MINLOT"); return "SKIPPED_MINLOT"
    if lots > spec["max_lots"]:
        log_event(label, "SIZE_CAP", str(lots)); return "SIZE_CAP"
    req = orders.build_market_order(aid, s["id"], sig["side"], vol, fin["stop_distance"], fin.get("target_distance"), label, "%s-%d" % (label, int(now.timestamp())))
    out = await orders.send(link, req, llm, spec["symbol"], llm, live)
    detail = "side=%s lots=%s stop=%.5f target=%s branch=%s" % (sig["side"], lots, fin["stop_distance"], fin.get("target_distance"), fin.get("branch", ""))
    code = "ORDER_DRY_RUN" if out.get("dry_run") else "ORDER_SENT"
    log_event(label, code, detail)
    return code


async def selfcheck(link, label, aid, now):
    """Read-only checks of the assumptions the bots rely on. Prints flags and ratios only, no prices."""
    spec = REGISTRY[label]
    syms = await symbol_info(link, aid, {spec["symbol"], "GBPUSD"})
    s = syms[spec["symbol"]]
    res = await link.call(GETBARS_REQ, {"ctidTraderAccountId": aid, "fromTimestamp": int((now - timedelta(days=2)).timestamp() * 1000),
                                        "toTimestamp": int(now.timestamp() * 1000), "period": PERIOD[spec["period"]], "symbolId": s["id"]}, GETBARS_RES)
    bars = [bar_from_trendbar(tb) for tb in res.get("trendbar", [])]
    q = await get_quotes(link, aid, {s["id"]})
    bid, ask = q.get(s["id"], (None, None))
    out = {"bars_returned": len(bars), "lotSize": s["lotSize"], "minVolume": s["minVolume"], "stepVolume": s["stepVolume"]}
    if bars:
        out["last_bar_age_min"] = round((now - bars[-1]["t"]).total_seconds() / 60, 1)
        if bid and ask:
            out["quote_vs_last_close_ratio"] = round((bid + ask) / 2 / bars[-1]["c"], 5)
            out["price_scale_ok"] = abs(out["quote_vs_last_close_ratio"] - 1) < 0.01
    out["quote_received"] = bool(bid and ask)
    return out


async def main(argv):
    label = argv[0]
    live = "--live" in argv and os.environ.get("CONTEST_LIVE") == "1"
    if "--live" in argv and not live:
        print("--live given but CONTEST_LIVE is not 1: running as a dry run")
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    if any(not os.environ.get(x) for x in need):
        print("missing secrets:", ", ".join(x for x in need if not os.environ.get(x))); return 2
    import websockets
    cfg = k.load_config(); llm = k.parse_label(label)[0]
    try:
        async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
            link = c.Link(ws)
            aid, _ = await safety.resolve(link, c, *[os.environ[x] for x in need], llm, cfg)
            if "--selfcheck" in argv:
                print(label, json.dumps(await selfcheck(link, label, aid, datetime.now(timezone.utc)))); return 0
            code = await run_bot(link, label, llm, aid, datetime.now(timezone.utc), live)
        print(label, code, "(live)" if live else "(dry run)")
        return 0
    except Exception as e:  # never include secrets in the message
        log_event(label, "RUNNER_FAULT", ("%s: %s" % (type(e).__name__, e))[:160].replace(",", ";"))             # runner-side fault: that day is exempt from the idle-day deduction
        print("run error:", type(e).__name__, str(e)[:200]); return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
