"""Pre-registered Test A (price only): sweep + reclaim of the prior UTC day's low/high, M15, paper only. Rules fixed by GLM's prompt of 2026-12-05 BEFORE any result was seen.
4 configs: {long at prior-day low, short at prior-day high} x {R: enter next open after the setup bar, B: enter at the open after the first later bar that closes beyond the setup bar's extreme, within 16 bars}.
Setup (long): Low < PDL, PDL - Low <= 0.10 ATR(14), Close >= PDL + 0.10 ATR. Stop = setup low - 0.15 ATR (short: high + 0.15 ATR). Target +1.0 ATR from entry or 16 bars.
Filters: entry 07:00-16:45 UTC; skip a day if the prior day's range > 2.5 x ATR20 (declared deviation: ATR20 of UTC-day ranges built from the M15 bars, not broker D1 bars); cost 1.5 x spread / stop <= 0.20 R;
max 1 setup per side per day per instrument; one position at a time (engine). Judged on the HOLDOUT (last 20% by time) only. Pass: n >= 80, mean R > 0, t >= 2, still > 0 at spread x2, and mean above the 97.5th percentile of a
null league (1,000 random-entry runs per config: same instrument-days and side, entry bar drawn at random inside the window, stop distance in ATR units copied from the real trade, same target and time exit).
Usage: python sweep_reclaim.py  -> out/sweep_reclaim_report.md"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as se, backtest as bt

BUF = bt.SPREAD_BUFFER; CAP = 0.20; HOLD = 16; NULL_RUNS = 1000
WIN0, WIN1 = 7 * 60, 16 * 60 + 45


def minute(ms):
    return int((ms // 60000) % 1440)


def day_levels(d):
    t = d["t"]; day = t // 86400000; out = {}
    for x in np.unique(day):
        m = day == x
        out[int(x)] = (float(d["l"][m].min()), float(d["h"][m].max()), int(m.sum()))
    return day, out


def prior_ok(levels, x):
    """Prior trading day (up to 4 calendar days back), full-ish day, and the ATR20 of day ranges before x."""
    p = x - 1
    while p not in levels and p > x - 4:
        p -= 1
    if p not in levels or levels[p][2] < 40:
        return None
    rng = [levels[k][1] - levels[k][0] for k in sorted(levels) if k < x and levels[k][2] >= 40][-20:]
    if len(rng) < 10:
        return None
    return p, float(np.mean(rng))


def events(d, side_want, variant):
    """Setups -> list of (signal_bar_index, stop_level, atr_at_setup, day)."""
    t, o, h, l, c, a = d["t"], d["o"], d["h"], d["l"], d["c"], d["atr"]
    day, lv = day_levels(d); n = len(t); res = []; seen = set()
    for i in range(150, n - 2):
        A = a[i]
        if not (np.isfinite(A) and A > 0):
            continue
        x = int(day[i]); pk = prior_ok(lv, x)
        if pk is None:
            continue
        p, atr_d = pk
        if lv[p][1] - lv[p][0] > 2.5 * atr_d or (x, side_want) in seen:
            continue
        PDL, PDH = lv[p][0], lv[p][1]
        if side_want == 1:
            ok = l[i] < PDL and PDL - l[i] <= 0.10 * A and c[i] >= PDL + 0.10 * A; stop_lvl = l[i] - 0.15 * A
        else:
            ok = h[i] > PDH and h[i] - PDH <= 0.10 * A and c[i] <= PDH - 0.10 * A; stop_lvl = h[i] + 0.15 * A
        if not ok:
            continue
        sig = i
        if variant == "B":
            sig = None
            for j in range(i + 1, min(n - 2, i + 1 + HOLD)):
                if (side_want == 1 and c[j] > h[i]) or (side_want == -1 and c[j] < l[i]):
                    sig = j; break
            if sig is None:
                continue
        if not (WIN0 <= minute(t[sig + 1]) < WIN1):
            continue
        seen.add((x, side_want)); res.append((sig, stop_lvl, float(A), x))
    return res


def one_trade(d, e, s, stop_d, tgt_d, spread):
    """Enter at open of bar e. Same fill rules as backtest.simulate (stop first inside a bar, gap fills at the worse price, time exit at the close)."""
    o, h, l, c = d["o"], d["h"], d["l"], d["c"]; n = len(c)
    entry = o[e]; sl = entry - s * stop_d; tp = entry + s * tgt_d; last = min(n - 1, e + HOLD)
    for j in range(e, last + 1):
        if s == 1:
            if l[j] <= sl:
                return (min(sl, o[j]) if j > e else sl, j)
            if h[j] >= tp:
                return (tp, j)
        else:
            if h[j] >= sl:
                return (max(sl, o[j]) if j > e else sl, j)
            if l[j] <= tp:
                return (tp, j)
    return (c[last], last)


def r_of(d, e, s, stop_d, tgt_d, spread, mult=1.0):
    px, j = one_trade(d, e, s, stop_d, tgt_d, spread)
    return (s * (px - d["o"][e]) - spread * BUF * mult) / stop_d, j


def real_trades(U, side, variant):
    """All qualifying trades in time order per instrument with the one-position rule. Returns list of dict(name, t, r, r2, e, stopATR, day)."""
    out = []
    for name, d in U.items():
        busy = -1
        for sig, stop_lvl, A, x in events(d, side, variant):
            e = sig + 1
            if e <= busy:
                continue
            stop_d = abs(d["o"][e] - stop_lvl)
            if not (stop_d > 0) or BUF * d["spread"] / stop_d > CAP:
                continue
            r, j = r_of(d, e, side, stop_d, A, d["spread"]); r2, _ = r_of(d, e, side, stop_d, A, d["spread"], 2.0)
            busy = j
            out.append({"name": name, "t": int(d["t"][e]), "r": float(r), "r2": float(r2), "e": e, "k": stop_d / A, "day": x})
    return sorted(out, key=lambda z: z["t"])


def null_league(U, trades, side, rng):
    """Random-entry null: for each real holdout trade pick a random bar on the same instrument-day inside the window; same stop in ATR units and target."""
    pools = {}
    for z in trades:
        d = U[z["name"]]; key = (z["name"], z["day"])
        if key not in pools:
            m = np.where(((d["t"] // 86400000) == z["day"]) & np.array([WIN0 <= minute(x) < WIN1 for x in d["t"]]) & np.isfinite(d["atr"]))[0]
            pools[key] = m[(m > 150) & (m < len(d["t"]) - 2)]
    means = []
    for _ in range(NULL_RUNS):
        rs = []
        for z in trades:
            pool = pools[(z["name"], z["day"])]
            if len(pool) == 0:
                continue
            d = U[z["name"]]; e = int(rng.choice(pool)); A = d["atr"][e - 1]
            if not (A > 0):
                continue
            sd = z["k"] * A
            if BUF * d["spread"] / sd > CAP:
                continue
            rs.append(r_of(d, e, side, sd, A, d["spread"])[0])
        means.append(np.mean(rs) if rs else 0.0)
    return np.array(means)


def summarize(rs, days=None):
    a = np.asarray(rs, float); n = len(a)
    if n == 0:
        return {"n": 0, "mean": 0.0, "t": 0.0, "win": 0.0, "dd": 0.0}
    sd = a.std(ddof=1) if n > 1 else 0.0
    eq = np.cumsum(a)
    return {"n": n, "mean": float(a.mean()), "t": float(a.mean() / (sd / n ** 0.5)) if sd > 0 else 0.0, "win": float((a > 0).mean()), "dd": float((np.maximum.accumulate(eq) - eq).max())}


def run():
    U = se.load_universe("M15"); cut = se.segments(U); rng = np.random.default_rng(20261205)
    L = ["# Sweep + reclaim, Test A (price only, pre-registered). Paper only. Generated %s UTC" % time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "",
         "Data: %d instruments, M15, holdout = trades entered after %s UTC (last 20%%). Rules: see the header of `sweep_reclaim.py` (fixed before any result)." % (len(U), time.strftime("%Y-%m-%d %H:%M", time.gmtime(cut[1] / 1000))), "",
         "| config | all-period n | holdout n | holdout mean R | t | win % | max DD (R) | spread x2 mean R | null 97.5th pct | verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
    detail = []
    for side, sn in ((1, "long@PDL"), (-1, "short@PDH")):
        for var in ("R", "B"):
            tr = real_trades(U, side, var); ho = [z for z in tr if z["t"] >= cut[1]]
            s = summarize([z["r"] for z in ho]); s2 = float(np.mean([z["r2"] for z in ho])) if ho else 0.0
            nl = null_league(U, ho, side, rng) if ho else np.array([0.0]); p975 = float(np.percentile(nl, 97.5))
            ok = s["n"] >= 80 and s["mean"] > 0 and s["t"] >= 2 and s2 > 0 and s["mean"] > p975
            why = "PASS" if ok else ("INCONCLUSIVE: n %d < 80" % s["n"] if s["n"] < 80 else "FAIL")
            if not ok and s["n"] >= 80:
                why += " (" + ", ".join(k for k, v in (("mean<=0", s["mean"] <= 0), ("t<2", s["t"] < 2), ("x2 stress<=0", s2 <= 0), ("not above null", s["mean"] <= p975)) if v) + ")"
            L.append("| %s %s | %d | %d | %+.3f | %.2f | %.0f | %.1f | %+.3f | %+.3f | %s |" % (sn, var, len(tr), s["n"], s["mean"], s["t"], 100 * s["win"], s["dd"], s2, p975, why))
            if ho:
                byday = {}
                for z in ho:
                    byday[z["day"]] = byday.get(z["day"], 0.0) + z["r"]
                detail.append("- %s %s: %d holdout trades on %d days; %.0f%% of trading days >= 0R; null league mean %+.3f (sd %.3f)." % (sn, var, len(ho), len(byday), 100 * np.mean([v >= 0 for v in byday.values()]), nl.mean(), nl.std()))
    pooled = [z for sd_, v in ((1, "R"), (-1, "R")) for z in real_trades(U, sd_, v) if z["t"] >= cut[1]]
    ps = summarize([z["r"] for z in pooled])
    L += ["", "## Detail", *detail, "", "## Pooled long+short, variant R (declared secondary, informational only)",
          "holdout n %d, mean %+.3f R, t %.2f, win %.0f%%, max DD %.1f R" % (ps["n"], ps["mean"], ps["t"], 100 * ps["win"], ps["dd"]),
          "", "## Notes", "- Multiple-testing ledger: +4 configs (the four above); the pooled line is informational and adds no pass.",
          "- Events on the same day across correlated markets are not independent, so real significance is lower than the t values suggest.",
          "- Null league ignores the one-position rule inside a run (slightly more trades than the engine allows).",
          "- Deviation: the prior-day range filter uses ATR20 of UTC-day ranges from the M15 bars (84 days of data), not broker D1 bars."]
    os.makedirs(se.OUT, exist_ok=True)
    open(os.path.join(se.OUT, "sweep_reclaim_report.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    run()
