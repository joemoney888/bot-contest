"""Volume-profile proxy from the video review: previous-day value area (VAL/VAH) and point of control (POC), built from hourly bars.
Broker tick volume (not real or order-flow volume) is spread evenly over each bar's high-low range across price bins. Day = UTC calendar day.
Each bar only ever sees the profile of the PREVIOUS day that had enough bars, so nothing from today leaks in."""
import numpy as np

DAY_MS = 86400000
NBINS = 40
VA_FRAC = 0.70
MIN_BARS = 8


def day_profile(h, l, v):
    lo, hi = float(l.min()), float(h.max())
    if hi <= lo:
        return None
    bs = (hi - lo) / NBINS
    vol = np.zeros(NBINS)
    for hh, ll, vv in zip(h, l, v):
        a = min(NBINS - 1, int((ll - lo) / bs)); b = min(NBINS - 1, int((hh - lo) / bs))
        vol[a:b + 1] += max(float(vv), 1.0) / (b - a + 1)
    poc_i = int(vol.argmax()); inc = vol[poc_i]; a = b = poc_i; total = vol.sum()
    while inc < VA_FRAC * total and (a > 0 or b < NBINS - 1):
        up = vol[b + 1] if b < NBINS - 1 else -1.0; dn = vol[a - 1] if a > 0 else -1.0
        if up >= dn:
            b += 1; inc += vol[b]
        else:
            a -= 1; inc += vol[a]
    return lo + a * bs, lo + (b + 1) * bs, lo + (poc_i + 0.5) * bs


def prev_day_levels(d):
    """Arrays val, vah, poc aligned to the bars: levels of the most recent earlier UTC day with at least MIN_BARS bars (nan before any exists)."""
    if "_va" in d:
        return d["_va"]
    t = d["t"]; day = t // DAY_MS; n = len(t)
    v = d["v"] if "v" in d else np.ones(n)
    val = np.full(n, np.nan); vah = np.full(n, np.nan); poc = np.full(n, np.nan)
    cur = None; prof = None; start = 0
    days = np.flatnonzero(np.diff(day, prepend=day[0] - 1))
    ends = np.append(days[1:], n)
    last = None
    for s, e in zip(days, ends):
        if last is not None:
            val[s:e], vah[s:e], poc[s:e] = last
        if e - s >= MIN_BARS:
            p = day_profile(d["h"][s:e], d["l"][s:e], v[s:e])
            if p:
                last = p
    d["_va"] = (val, vah, poc)
    return d["_va"]
