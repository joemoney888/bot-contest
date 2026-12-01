"""Major-swing trend state (from the reviewed video) on a higher timeframe, mapped onto the trading bars without look-ahead.
Swings are confirmed pivots (a pivot at bar k is only known at bar k+w). Trend states: +1 up, -1 down, 0 neutral/possible reversal.
Up: a close above the last confirmed swing high (breaking it) starts/continues an uptrend; the last confirmed swing low is the level that must hold,
and a close below it returns to neutral. Neutral breaks the last swing high (up) or low (down) to resume/flip. Mirror for down.
`level` is the most recently broken swing level (the zone the retest strategy trades from). This is a mechanical approximation of an admittedly
discretionary method."""
import numpy as np

HOUR_MS = 3600000


def resample(d, hours=4):
    """Aggregate base bars into `hours` buckets aligned to UTC. Returns dict with open/high/low/close, bucket start t and end time (start + hours)."""
    b = d["t"] // (hours * HOUR_MS)
    idx = np.flatnonzero(np.diff(b, prepend=b[0] - 1))                  # first base bar of each bucket
    ends = np.append(idx[1:], len(b))
    o = d["o"][idx]; c = d["c"][ends - 1]
    h = np.array([d["h"][s:e].max() for s, e in zip(idx, ends)]); l = np.array([d["l"][s:e].min() for s, e in zip(idx, ends)])
    return {"o": o, "h": h, "l": l, "c": c, "end": (b[idx] + 1) * hours * HOUR_MS}


def swing_state(h, l, c, w):
    n = len(c); trend = np.zeros(n, int); level = np.full(n, np.nan)
    sh = sl = None; broken_h = broken_l = None; cur, lev = 0, np.nan
    for i in range(n):
        k = i - w
        if k >= w:                                                       # pivot at k is confirmed once w later bars exist
            if h[k] >= h[k - w:i + 1].max():
                sh = h[k]
            if l[k] <= l[k - w:i + 1].min():
                sl = l[k]
        if cur == 1:
            if sl is not None and c[i] < sl:
                cur = 0
            elif sh is not None and c[i] > sh and sh != broken_h:
                lev, broken_h = sh, sh
        elif cur == -1:
            if sh is not None and c[i] > sh:
                cur = 0
            elif sl is not None and c[i] < sl and sl != broken_l:
                lev, broken_l = sl, sl
        if cur == 0:
            if sh is not None and c[i] > sh:
                cur, lev, broken_h = 1, sh, sh
            elif sl is not None and c[i] < sl:
                cur, lev, broken_l = -1, sl, sl
        trend[i], level[i] = cur, lev
    return trend, level


def htf_map(d, w, hours=4):
    """Trend and broken level for every base bar, using only higher-timeframe bars that have CLOSED by the base bar's close."""
    cache = d.setdefault("_swing", {})
    key = (w, hours)
    if key in cache:
        return cache[key]
    r = resample(d, hours)
    trend, level = swing_state(r["h"], r["l"], r["c"], w)
    base_close = d["t"] + (d["t"][1] - d["t"][0] if len(d["t"]) > 1 else HOUR_MS)   # bar close time (base bars are one period long)
    j = np.searchsorted(r["end"], base_close, side="right") - 1          # last HTF bar fully closed at the base bar's close
    t_out = np.where(j >= 0, trend[np.maximum(j, 0)], 0); l_out = np.where(j >= 0, level[np.maximum(j, 0)], np.nan)
    cache[key] = (t_out, l_out)
    return cache[key]
