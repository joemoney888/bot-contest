"""Ami post-mortem: reads the contest bots' closed trades (logs/deals_*.json) and order log (logs/bot_events.csv), rebuilds why each trade was taken,
what happened, and what hourly price data says in hindsight. Writes a plain-English markdown report. Read-only: it never touches bots, runner or scoring.

Usage: python research/postmortem.py [start YYYY-MM-DD] [end YYYY-MM-DD]   (UTC dates, default: last 7 days of trades found)
Output: research/out/postmortem_<start>_<end>.md and .json

Limits (stated in every report): hourly bars only (no tick or 1-minute data), spread not in the deal export, one week is a tiny sample,
hindsight is not a rule: nothing here is tuned or promoted without a pre-registered test."""
import csv, datetime as dt, glob, gzip, json, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOGS = os.path.join(ROOT, "logs")
BARS = os.path.join(HERE, "data", "bars")
OUT = os.path.join(HERE, "out")
R_GBP = 500.0                      # runner: 1R = GBP 500 for every contest bot
UTC = dt.timezone.utc

WHY = {   # plain-English description of each bot's rule, from the committed bot code
    "GLM-A": {"rule": "GLM-A trades GBPUSD in the direction of the 63-day trend. Its first 15-minute close back through the 20-period average in that direction, between 07:30 and 16:00 London, triggers an entry (2R target, stop about 2.5 times recent volatility, out at 16:30).",
              "idle": "GLM-A had no trigger that day, so at about 15:30 London it opened a trade anyway in the trend direction. The score charges 0.25R for a day with no trade, so this is a cost-avoidance trade with no claimed edge."},
    "GLM-B": {"rule": "GLM-B trades gold in the direction of the 20-day trend. A 15-minute close beyond the previous eight bars' high or low, between 14:00 and 19:00 London, triggers an entry (stop about 2 times recent volatility, target 2.5 times the stop, out at 20:45).",
              "idle": "GLM-B had no trigger that day, so at about 18:30 London it opened a trade anyway in the trend direction with a 1R target. This avoids the 0.25R idle-day charge; no edge is claimed."},
    "GLM-C": {"rule": "GLM-C buys the Nasdaq 100 every Monday to Thursday at 15:55 New York and holds overnight to 09:30 the next trading day, with a stop 1.2% below. It bets on the overnight drift.",
              "idle": ""},
    "Claude-A": {"rule": "Claude-A watches the Asian-session range (00:00 to 07:00 London). If price breaks out of it before 11:00 and then closes back inside within two hours, it fades the failed breakout (stop beyond the excursion, target 1.5R, out at 12:30).",
                 "idle": "Claude-A had no failed breakout, so at about 10:30 London it opened a trade in the direction of the 20-period average with a 1R target. That avoids the 0.25R idle-day charge; no edge is claimed."},
    "Claude-B": {"rule": "Claude-B fades stretched gold. When a 15-minute close is more than 2.5 volatility units away from its 20-period average, it trades back toward the average (stop 1.5 volatility units, out by 20:45 or after 4 hours).",
                 "idle": "Claude-B had no stretch signal, so at about 16:00 London it opened a trade in the direction of the 20-period average with a 1R target. That avoids the 0.25R idle-day charge; no edge is claimed."},
    "Claude-C": {"rule": "Claude-C fades the Nasdaq opening gap. If the 09:30 New York open gaps 0.35% or more from the previous close and the first five-minute bar runs against the gap, it trades back toward the previous close (stop 0.3%, out at 11:30).",
                 "idle": "Claude-C had no gap signal, so at about 10:00 New York it opened a trade in the direction of the move since the open with a 1R target. That avoids the 0.25R idle-day charge; no edge is claimed."},
    "ChatGPT-A": {"rule": "ChatGPT-A looks for a fast one-way move in GBPUSD: four 15-minute bars where at least three have real bodies in the same direction and the move covers most of the range, between 07:30 and 11:30 London. It trades in the direction of the move (stop 2.5 times recent volatility or 20 pips, target 1.5R).",
                  "idle": ""},
}
IDLE_BRANCHES = ("FALLBACK", "ACTIVITY")


def load_bars(symbol):
    path = os.path.join(BARS, symbol.replace("#", "_") + "_H1.csv.gz")
    if not os.path.exists(path):
        return None
    a = np.loadtxt(gzip.open(path, "rt"), delimiter=",", skiprows=1)
    return {"t": a[:, 0].astype("int64"), "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4]}


def ema(x, n):
    k = 2.0 / (n + 1); out = np.empty(len(x)); out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + k * (x[i] - out[i - 1])
    return out


def atr(h, l, c, n=14):
    tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
    out = np.full(len(c), np.nan)
    if len(tr) < n:
        return out
    a = tr[:n].mean(); out[n] = a
    for i in range(n, len(tr)):
        a = (a * (n - 1) + tr[i]) / n; out[i + 1] = a
    return out


def parse_detail(d):
    out = {}
    for m in re.finditer(r"(\w+)=([^\s]+)", d or ""):
        out[m.group(1)] = m.group(2)
    return out


def load_trades(logs=LOGS):
    names = {}
    with open(os.path.join(logs, "symbols.csv")) as f:
        for r in csv.DictReader(f):
            names[r["symbolId"]] = r["name"]
    events = []
    with open(os.path.join(logs, "bot_events.csv")) as f:
        for r in csv.DictReader(f):
            events.append(r)
    sent = [(dt.datetime.strptime(e["ts_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC), e["label"], parse_detail(e["detail"]))
            for e in events if e["code"] == "ORDER_SENT"]
    tex = [(dt.datetime.strptime(e["ts_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC), e["label"]) for e in events if e["code"] == "TIME_EXIT"]
    trades = []
    for path in sorted(glob.glob(os.path.join(logs, "deals_*.json"))):
        for pid, ds in group_by_position(json.load(open(path))).items():
            ds.sort(key=lambda x: x["executionTimestamp"])
            cl = [x for x in ds if x.get("closePositionDetail")]
            op = [x for x in ds if not x.get("closePositionDetail")]
            if not cl or not op:
                continue
            c, o = cl[-1], op[0]
            vol = sum(x["filledVolume"] for x in cl)                                   # a close can be filled in several partial deals
            px = sum(x["executionPrice"] * x["filledVolume"] for x in cl) / vol
            t_in = dt.datetime.fromtimestamp(o["executionTimestamp"] / 1000, UTC)
            t_out = dt.datetime.fromtimestamp(c["executionTimestamp"] / 1000, UTC)
            label = c["label"]
            ev = next((d for (ts, lb, d) in sent if lb == label and abs((ts - t_in).total_seconds()) <= 60), {})
            time_exit = any(lb == label and abs((ts - t_out).total_seconds()) <= 90 for ts, lb in tex)
            cp = c["closePositionDetail"]
            gross = sum(x["closePositionDetail"]["grossProfit"] for x in cl) / 100.0; comm = sum(x["closePositionDetail"]["commission"] for x in cl) / 100.0
            trades.append({"bot": label, "family": re.sub(r"-v\d+$", "", label), "symbol": names.get(str(c["symbolId"]), str(c["symbolId"])),
                           "side": "BUY" if o["tradeSide"] == 1 else "SELL", "t_in": t_in, "t_out": t_out, "entry": cp["entryPrice"], "exit": px, "n_fills": len(cl),
                           "gross": gross, "commission": comm, "net": gross + comm, "net_r": (gross + comm) / R_GBP,
                           "branch": ev.get("branch", ""), "stop_dist": float(ev["stop"]) if "stop" in ev else None,
                           "target_dist": float(ev["target"]) if ev.get("target", "None") != "None" and "target" in ev else None, "time_exit": time_exit})
    trades.sort(key=lambda t: t["t_in"])
    return trades


def group_by_position(deals):
    by = {}
    for x in deals:
        by.setdefault(x["positionId"], []).append(x)
    return by


def exit_reason(t):
    adverse = (t["entry"] - t["exit"]) if t["side"] == "BUY" else (t["exit"] - t["entry"])
    t["adverse_move"] = adverse
    if t["time_exit"]:
        return "time"
    sd, td = t["stop_dist"], t["target_dist"]
    if sd and adverse >= 0.9 * sd:
        return "stop"
    if td and -adverse >= 0.9 * td:
        return "target"
    return "other"


def hindsight(t, bars):
    """Hourly-bar context. Everything uses data that existed at the time for context; excursions and after-move are labelled hindsight."""
    out = {"z_ema": None, "trend24_atr": None, "aligned": None, "mae_r": None, "mfe_r": None, "after4h_r": None}
    if bars is None or not t["stop_dist"]:
        return out
    ts = int(t["t_in"].timestamp() * 1000); te = int(t["t_out"].timestamp() * 1000)
    i = int(np.searchsorted(bars["t"], ts, side="right")) - 1          # bar containing the entry; previous bar is the last closed one
    if i < 30:
        return out
    c, h, l = bars["c"], bars["h"], bars["l"]
    e = ema(c, 20); a = atr(h, l, c)
    j = i - 1
    if not np.isnan(a[j]) and a[j] > 0:
        out["z_ema"] = float((c[j] - e[j]) / a[j]); out["trend24_atr"] = float((c[j] - c[j - 24]) / a[j]) if j >= 24 else None
        if out["trend24_atr"] is not None:
            out["aligned"] = (out["trend24_atr"] > 0) == (t["side"] == "BUY")
    hour = 3600 * 1000
    inside = [k for k in range(len(bars["t"])) if bars["t"][k] >= ts and bars["t"][k] + hour <= te]      # only whole hourly bars inside the trade (no pre-entry leakage)
    sd = t["stop_dist"]
    if inside:
        hi, lo = h[inside].max(), l[inside].min()
        fav = (hi - t["entry"]) if t["side"] == "BUY" else (t["entry"] - lo)
        adv = (t["entry"] - lo) if t["side"] == "BUY" else (hi - t["entry"])
        out["mfe_r"] = float(max(fav, 0) / sd); out["mae_r"] = float(max(adv, 0) / sd)
    k = int(np.searchsorted(bars["t"], te + 4 * hour, side="left"))
    if k < len(bars["t"]) and bars["t"][k] <= te + 5 * hour:
        move = (bars["o"][k] - t["exit"]) if t["side"] == "BUY" else (t["exit"] - bars["o"][k])
        out["after4h_r"] = float(move / sd)
    return out


def sentence(t, h):
    fam = t["family"]; w = WHY.get(fam, {"rule": fam, "idle": ""})
    idle = any(t["branch"].startswith(b) for b in IDLE_BRANCHES)
    why = w["idle"] if idle and w["idle"] else w["rule"]
    held = (t["t_out"] - t["t_in"]).total_seconds() / 60
    held_txt = f"{held:.0f} minutes" if held < 120 else f"{held / 60:.1f} hours"
    er = t["exit_reason"]
    sd = t["stop_dist"]
    move_r = (t["exit"] - t["entry"]) / sd if sd else None
    if er == "stop":
        slip = (t["adverse_move"] - sd) / sd
        what = f"The stop was hit after {held_txt}" + (f", and the fill was {slip:.2f}R beyond the planned stop (slippage through a fast move)." if slip > 0.15 else ".")
    elif er == "time":
        direction = "against" if t["net"] < 0 else "in favour"
        what = f"Neither the stop nor the target was hit. The scheduled time exit closed it after {held_txt}, with price {abs(move_r):.2f}R {direction}." if move_r is not None else f"Closed by the scheduled time exit after {held_txt}."
    elif er == "target":
        what = f"The target was hit after {held_txt}."
    else:
        what = f"Closed after {held_txt}."
    parts = []
    if h["aligned"] is not None:
        tr = "up" if h["trend24_atr"] > 0 else "down"
        parts.append(f"Over the previous 24 hours price had moved {tr} {abs(h['trend24_atr']):.1f} volatility units, so the trade was " + ("with" if h["aligned"] else "against") + " that short-term trend.")
    if h["mfe_r"] is not None and h["mae_r"] is not None:
        parts.append(f"Whole-hour bars during the trade show it went at most {h['mfe_r']:.1f}R in favour and {h['mae_r']:.1f}R against.")
    elif held < 60:
        parts.append("The trade was shorter than one hourly bar, so hourly data cannot show its path.")
    if h["after4h_r"] is not None:
        if h["after4h_r"] > 0.5:
            parts.append(f"Four hours after the exit price was another {abs(h['after4h_r']):.1f}R in the trade's favour: " + ("it recovered after the stop-out, so the stop sat inside normal noise or the entry was early." if er == "stop" else "the trade would have recovered if held longer."))
        elif h["after4h_r"] < -0.5:
            parts.append(f"Four hours after the exit price was another {abs(h['after4h_r']):.1f}R against the trade, so the exit was not the problem; the signal was wrong.")
        else:
            parts.append("Four hours after the exit price was close to the exit level, so the exit was about right.")
    for lab, tt in (("started", t["t_in"]), ("ended", t["t_out"])):
        mins = tt.hour * 60 + tt.minute
        if tt.weekday() < 5 and any(abs(mins - m) <= 3 for m in (13 * 60 + 30, 15 * 60)):
            parts.append(f"The trade {lab} within minutes of {tt:%H:%M} UTC, when major US data is normally released (not checked against the calendar for this date).")
            break
    cost = f"Commission cost GBP {abs(t['commission']):.2f}." if abs(t["commission"]) > 0.5 else "Commission was zero on this symbol."
    parts.append(cost)
    return why, what, " ".join(parts)


def summarise(trades):
    def agg(rows):
        n = len(rows); return {"n": n, "net_r": round(sum(r["net_r"] for r in rows), 2), "wins": sum(1 for r in rows if r["net"] > 0),
                               "gross_r": round(sum(r["gross"] for r in rows) / R_GBP, 2), "commission_r": round(sum(r["commission"] for r in rows) / R_GBP, 2)}
    s = {"all": agg(trades)}
    s["by_bot"] = {f: agg([t for t in trades if t["family"] == f]) for f in sorted({t["family"] for t in trades})}
    s["idle_day_trades"] = agg([t for t in trades if any(t["branch"].startswith(b) for b in IDLE_BRANCHES)])
    s["rule_trades"] = agg([t for t in trades if not any(t["branch"].startswith(b) for b in IDLE_BRANCHES)])
    s["by_exit"] = {k: agg([t for t in trades if t["exit_reason"] == k]) for k in sorted({t["exit_reason"] for t in trades})}
    al = [t for t in trades if t["hind"]["aligned"] is True]; ag = [t for t in trades if t["hind"]["aligned"] is False]
    s["with_24h_trend"] = agg(al); s["against_24h_trend"] = agg(ag)
    s["by_symbol"] = {k: agg([t for t in trades if t["symbol"] == k]) for k in sorted({t["symbol"] for t in trades})}
    s["direction"] = {}
    for k in s["by_symbol"]:
        rows = [t for t in trades if t["symbol"] == k]
        s["direction"][k] = {"buys": sum(1 for t in rows if t["side"] == "BUY"), "sells": sum(1 for t in rows if t["side"] == "SELL"),
                             "market_move_pct": None}
        bars = load_bars(k)
        if bars is not None:
            t0 = int(rows[0]["t_in"].timestamp() * 1000); t1 = int(rows[-1]["t_out"].timestamp() * 1000)
            i0 = int(np.searchsorted(bars["t"], t0, side="right")) - 1; i1 = int(np.searchsorted(bars["t"], t1, side="right")) - 1
            if 0 <= i0 < len(bars["o"]) and 0 <= i1 < len(bars["o"]):
                s["direction"][k]["market_move_pct"] = round(float((bars["c"][i1] / bars["o"][i0] - 1) * 100), 2)
    stops = [t for t in trades if t["exit_reason"] == "stop"]
    s["stops_within_45min"] = sum(1 for t in stops if (t["t_out"] - t["t_in"]).total_seconds() <= 45 * 60)
    s["stops"] = len(stops)
    s["stop_then_recovered"] = sum(1 for t in stops if (t["hind"]["after4h_r"] or 0) > 0.5)
    return s


def run(start=None, end=None):
    trades = load_trades()
    cache = {}
    for t in trades:
        t["exit_reason"] = exit_reason(t)
        sym = t["symbol"]
        if sym not in cache:
            cache[sym] = load_bars(sym)
        t["hind"] = hindsight(t, cache[sym])
    if start:
        trades = [t for t in trades if t["t_in"].date() >= dt.date.fromisoformat(start)]
    if end:
        trades = [t for t in trades if t["t_in"].date() <= dt.date.fromisoformat(end)]
    return trades, summarise(trades) if trades else {}


def render(trades, s):
    d0, d1 = trades[0]["t_in"].date(), trades[-1]["t_in"].date()
    L = [f"# Ami post-mortem: contest bot trades {d0} to {d1} (UTC)", "",
         "Read-only review. 1R = GBP 500. Net R = gross profit plus commission; spread is already inside the fill prices. Hindsight comes from hourly bars only.", ""]
    a = s["all"]
    L += ["## The week in numbers", "",
          f"- {a['n']} closed trades, {a['wins']} winners, net {a['net_r']:+.2f}R (gross {a['gross_r']:+.2f}R, commission {a['commission_r']:+.2f}R).",
          f"- Trades from each bot's own rule: {s['rule_trades']['n']} trades, net {s['rule_trades']['net_r']:+.2f}R. Trades taken only to avoid the idle-day charge: {s['idle_day_trades']['n']} trades, net {s['idle_day_trades']['net_r']:+.2f}R.",
          "- By exit: " + "; ".join(f"{k} {v['n']} trades {v['net_r']:+.2f}R" for k, v in s["by_exit"].items()) + ".",
          "- By bot: " + "; ".join(f"{k} {v['n']} trades {v['net_r']:+.2f}R" for k, v in s["by_bot"].items()) + ".",
          "- By symbol: " + "; ".join(f"{k} {v['n']} trades {v['net_r']:+.2f}R" for k, v in s["by_symbol"].items()) + ".",
          "- Direction against what the market did: " + "; ".join(f"{k} {v['sells']} sells, {v['buys']} buys while the market moved {v['market_move_pct']:+.2f}%" for k, v in s["direction"].items() if v["market_move_pct"] is not None) + ".",
          f"- {s['stops']} trades were stopped out; {s['stops_within_45min']} of them within 45 minutes; {s['stop_then_recovered']} of them saw price recover more than 0.5R in the trade's favour within four hours of the stop.",
          f"- Taken with the previous 24-hour trend: {s['with_24h_trend']['n']} trades {s['with_24h_trend']['net_r']:+.2f}R. Against it: {s['against_24h_trend']['n']} trades {s['against_24h_trend']['net_r']:+.2f}R.", ""]
    L += ["## Every losing trade", ""]
    n = 0
    for t in trades:
        if t["net"] >= 0:
            continue
        n += 1
        why, what, hs = sentence(t, t["hind"])
        L += [f"### {n}. {t['bot']} {t['side']} {t['symbol']}, {t['t_in']:%a %d %b %H:%M} UTC: {t['net_r']:+.2f}R (GBP {t['net']:+.2f})", "",
              f"**Why it was taken.** {why}", "", f"**What went wrong.** {what}", "", f"**Hindsight.** {hs}", ""]
    L += ["## Winners, for comparison", ""]
    for t in trades:
        if t["net"] >= 0:
            L.append(f"- {t['bot']} {t['side']} {t['symbol']}, {t['t_in']:%a %d %b %H:%M} UTC: {t['net_r']:+.2f}R, exit by {t['exit_reason']}, branch '{t['branch'] or 'rule'}'.")
    L += ["", "## What this can and cannot tell us", "",
          "- One week and about twenty trades cannot separate a weak rule from bad luck. Every pattern below is a hypothesis, not a finding.",
          "- Hourly bars hide what happens inside a trade, so stop-versus-target order and short trades are not visible.",
          "- Nothing here changes a scored bot. Any change needs a PM ruling and, for a new rule, a pre-registered test."]
    return "\n".join(L) + "\n"


def main(argv):
    start = argv[1] if len(argv) > 1 else None; end = argv[2] if len(argv) > 2 else None
    trades, s = run(start, end)
    if not trades:
        print("no trades in range"); return 1
    os.makedirs(OUT, exist_ok=True)
    tag = f"{trades[0]['t_in']:%Y-%m-%d}_{trades[-1]['t_in']:%Y-%m-%d}"
    with open(os.path.join(OUT, f"postmortem_{tag}.md"), "w") as f:
        f.write(render(trades, s))
    ser = [{**{k: (v.isoformat() if isinstance(v, dt.datetime) else v) for k, v in t.items()}} for t in trades]
    with open(os.path.join(OUT, f"postmortem_{tag}.json"), "w") as f:
        json.dump({"summary": s, "trades": ser}, f, indent=1, default=str)
    print(os.path.join(OUT, f"postmortem_{tag}.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
