"""Cost-aware bar simulator in R multiples. Signals are evaluated on a bar's close, entry is the next bar's open, one position at a time.
Prices are bid bars (cTrader trendbars). Each round trip pays the instrument's spread (snapshot x SPREAD_BUFFER); swap is ignored (holds are short).
If stop and target are both inside one bar the STOP is assumed hit first (conservative). Gaps fill at the worse of stop and open."""
import numpy as np

SPREAD_BUFFER = 1.5


def simulate(t, o, h, l, c, side, stop, target_mult, hold, spread, target_dist=None):
    """side[i] in {-1,0,1} and stop[i] > 0 are known at the close of bar i. Returns a list of (entry_time_ms, r). target_dist, if given, overrides the fixed target multiple."""
    n = len(c); trades = []; i = 0
    while i < n - 2:
        s = side[i]
        if s == 0 or not (stop[i] > 0) or not np.isfinite(stop[i]):
            i += 1; continue
        entry = o[i + 1]; sd = stop[i]
        sl = entry - s * sd
        if target_dist is not None and np.isfinite(target_dist[i]) and target_dist[i] > 0:     # per-trade target distance (e.g. back to the POC)
            tp = entry + s * target_dist[i]
        else:
            tp = entry + s * sd * target_mult if target_mult else None
        exit_px, j = None, i + 1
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
            j += 1
        if exit_px is None:
            j = last; exit_px = c[j]                          # time exit at the close of the last bar
        r = (s * (exit_px - entry) - spread * SPREAD_BUFFER) / sd
        trades.append((int(t[i + 1]), float(r)))
        i = j + 1
    return trades


def stats(rs):
    n = len(rs)
    if n == 0:
        return {"n": 0, "mean": 0.0, "t": 0.0, "win": 0.0, "total": 0.0}
    a = np.asarray(rs, float); m = float(a.mean())
    sd = float(a.std(ddof=1)) if n > 1 else 0.0
    return {"n": n, "mean": round(m, 4), "t": round(m / (sd / n ** 0.5), 2) if sd > 0 else 0.0, "win": round(float((a > 0).mean()), 3), "total": round(float(a.sum()), 2)}
