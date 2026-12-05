"""Cost-aware bar simulator in R multiples. Signals are evaluated on a bar's close, entry is the next bar's open, one position at a time.
Prices are bid bars (cTrader trendbars). Each round trip pays the instrument's spread (snapshot x SPREAD_BUFFER); swap is ignored (holds are short).
If stop and target are both inside one bar the STOP is assumed hit first (conservative). Gaps fill at the worse of stop and open."""
import numpy as np

SPREAD_BUFFER = 1.5


def simulate(t, o, h, l, c, side, stop, target_mult, hold, spread, target_dist=None, be_at=0.0, trail=0.0, max_cost=None, with_exit=False):
    """side[i] in {-1,0,1} and stop[i] > 0 are known at the close of bar i. Returns a list of (entry_time_ms, r). target_dist, if given, overrides the fixed target multiple.
    Trade management (both off by default): be_at = once the trade has been +be_at R in profit, move the stop to entry (break-even);
    trail = once +trail R in profit, trail the stop trail R behind the best price. A new stop only applies from the NEXT bar (no look-ahead),
    and the stop is still assumed to be hit before the target inside one bar."""
    n = len(c); trades = []; i = 0
    while i < n - 2:
        s = side[i]
        if s == 0 or not (stop[i] > 0) or not np.isfinite(stop[i]):
            i += 1; continue
        if max_cost is not None and SPREAD_BUFFER * spread / stop[i] > max_cost:      # cost gate: the job pays less than it costs, so do not take it
            i += 1; continue
        entry = o[i + 1]; sd = stop[i]
        sl = entry - s * sd
        if target_dist is not None and np.isfinite(target_dist[i]) and target_dist[i] > 0:     # per-trade target distance (e.g. back to the POC)
            tp = entry + s * target_dist[i]
        else:
            tp = entry + s * sd * target_mult if target_mult else None
        exit_px, j = None, i + 1
        best = entry
        last = min(n - 1, i + 1 + hold)
        while j <= last:
            hi, lo = h[j], l[j]
            if s == 1:
                if lo <= sl:
                    exit_px = min(sl, o[j]) if j > i + 1 else sl; break
                if tp is not None and hi >= tp:
                    exit_px = tp; break
            else:
                if hi >= sl:
                    exit_px = max(sl, o[j]) if j > i + 1 else sl; break
                if tp is not None and lo <= tp:
                    exit_px = tp; break
            if be_at >= 0.3 or trail >= 0.5:                  # management: update the stop for the next bar
                best = max(best, hi) if s == 1 else min(best, lo)
                fav = s * (best - entry) / sd
                if be_at >= 0.3 and fav >= be_at:
                    sl = max(sl, entry) if s == 1 else min(sl, entry)
                if trail >= 0.5 and fav >= trail:
                    sl = max(sl, best - trail * sd) if s == 1 else min(sl, best + trail * sd)
            j += 1
        if exit_px is None:
            j = last; exit_px = c[j]                          # time exit at the close of the last bar
        r = (s * (exit_px - entry) - spread * SPREAD_BUFFER) / sd
        trades.append((int(t[i + 1]), float(r), int(t[j])) if with_exit else (int(t[i + 1]), float(r)))
        i = j + 1
    return trades


def stats(rs):
    n = len(rs)
    if n == 0:
        return {"n": 0, "mean": 0.0, "t": 0.0, "win": 0.0, "total": 0.0}
    a = np.asarray(rs, float); m = float(a.mean())
    sd = float(a.std(ddof=1)) if n > 1 else 0.0
    return {"n": n, "mean": round(m, 4), "t": round(m / (sd / n ** 0.5), 2) if sd > 0 else 0.0, "win": round(float((a > 0).mean()), 3), "total": round(float(a.sum()), 2)}
