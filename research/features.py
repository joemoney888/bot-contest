"""Strictly causal market features. Every value at index t uses bars 0..t only; nothing is NaN-filled from the future.
Used by the ledger (features present at a decision) and by the regime study, so both describe the market the same way.

Causality notes (checked by tests): truncating the series at t and recomputing gives the same value at t.
templates.atr seeds its first 14 values with a mean that includes bars up to index 13 (a small look-ahead inside the warm-up); this module's ATR is NaN
until it has 14 true ranges, so it has none. The research search is protected from that by templates.WARMUP (150 bars)."""
import numpy as np

EMA_FAST, EMA_SLOW, ATR_N, RSI_N, ER_N, STATE_WINDOW = 20, 50, 14, 14, 24, 250


def ema(x, n):
    a = 2.0 / (n + 1); out = np.empty(len(x)); acc = float(x[0]) if len(x) else 0.0
    for i, v in enumerate(x):
        acc = a * v + (1 - a) * acc; out[i] = acc
    return out


def atr_wilder(h, l, c, n=ATR_N):
    """Wilder ATR. NaN for the first n bars (needs n true ranges, the first bar has no previous close)."""
    L = len(c); out = np.full(L, np.nan)
    if L <= n:
        return out
    tr = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))     # tr[k] belongs to bar k+1
    acc = tr[:n].mean(); out[n] = acc
    for k in range(n, len(tr)):
        acc = (acc * (n - 1) + tr[k]) / n; out[k + 1] = acc
    return out


def rsi_wilder(c, n=RSI_N):
    L = len(c); out = np.full(L, np.nan)
    if L <= n:
        return out
    d = np.diff(c); up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0)
    au, ad = up[:n].mean(), dn[:n].mean()
    out[n] = 100.0 if ad == 0 and au > 0 else (50.0 if ad == 0 else 100 - 100 / (1 + au / ad))
    for k in range(n, len(d)):
        au = (au * (n - 1) + up[k]) / n; ad = (ad * (n - 1) + dn[k]) / n
        out[k + 1] = 100.0 if ad == 0 and au > 0 else (50.0 if ad == 0 else 100 - 100 / (1 + au / ad))
    return out


def efficiency_ratio(c, n=ER_N):
    """Kaufman efficiency ratio: |net move over n bars| / (sum of |bar-to-bar moves| over the same n bars). 1 = straight line, near 0 = going nowhere."""
    L = len(c); out = np.full(L, np.nan)
    if L <= n:
        return out
    step = np.abs(np.diff(c)); cs = np.concatenate([[0.0], np.cumsum(step)])
    path = cs[n:] - cs[:-n]                                                                              # path[k] = sum of step[k..k+n-1], ends at bar k+n
    net = np.abs(c[n:] - c[:-n])
    with np.errstate(invalid="ignore", divide="ignore"):
        out[n:] = np.where(path > 0, net / path, np.nan)
    return out


def above_trailing_median(x, w=STATE_WINDOW):
    """1.0 where x[t] is strictly above the median of its own last w values (ending at t, inclusive), 0.0 otherwise, NaN until w valid values exist.
    A trailing window of the instrument's OWN past: no whole-history percentile, no tuned threshold."""
    L = len(x); out = np.full(L, np.nan)
    if L < w:
        return out
    win = np.lib.stride_tricks.sliding_window_view(x, w)                                                  # win[k] = x[k..k+w-1], ends at t=k+w-1
    ok = ~np.isnan(win).any(axis=1)
    med = np.full(len(win), np.nan); med[ok] = np.median(win[ok], axis=1)
    cur = x[w - 1:]
    res = np.where(ok, (cur > med).astype(float), np.nan)
    out[w - 1:] = res
    return out


class FeatureSet:
    """All causal features for one instrument's bars. `d` is a dict of numpy arrays t, o, h, l, c (as in research/search.py)."""

    def __init__(self, d, period_ms=3600000):
        self.t, self.c = d["t"], d["c"]; self.period_ms = period_ms
        c, h, l = d["c"], d["h"], d["l"]
        self.ema_fast, self.ema_slow = ema(c, EMA_FAST), ema(c, EMA_SLOW)
        self.atr = atr_wilder(h, l, c); self.atr_pct = self.atr / c * 100.0
        self.rsi = rsi_wilder(c); self.er = efficiency_ratio(c)
        self.vol_state = above_trailing_median(self.atr_pct)                       # V: 1 = volatility above its own recent median
        self.eff_state = above_trailing_median(self.er)                           # T: 1 = trending (efficient) above its own recent median
        with np.errstate(invalid="ignore"):
            self.dir_state = np.where(self.ema_fast > self.ema_slow, 1.0, 0.0)    # D: 1 = fast EMA above slow EMA
            self.ret_24 = np.full(len(c), np.nan); self.ret_24[ER_N:] = (c[ER_N:] / c[:-ER_N] - 1) * 100.0

    def at(self, i):
        """Features at bar index i (the bar's close is the decision moment). None for values not yet defined."""
        def f(a, nd=6):
            v = a[i]
            return None if not np.isfinite(v) else round(float(v), nd)
        close_ms = int(self.t[i]) + self.period_ms
        hr = (close_ms // 3600000) % 24
        return {"bar_open_ms": int(self.t[i]), "bar_close_ms": close_ms, "bars_since_series_start": int(i), "close": f(self.c),
                "ema20": f(self.ema_fast), "ema50": f(self.ema_slow), "atr14": f(self.atr), "atr14_pct": f(self.atr_pct), "rsi14": f(self.rsi, 3),
                "efficiency_ratio_24": f(self.er, 4), "return_24_bars_pct": f(self.ret_24, 4),
                "state_volatility_above_own_median": None if np.isnan(self.vol_state[i]) else int(self.vol_state[i]),
                "state_trending_above_own_median": None if np.isnan(self.eff_state[i]) else int(self.eff_state[i]),
                "state_fast_ema_above_slow": int(self.dir_state[i]),
                "hour_utc_at_close": int(hr), "weekday_at_close": int(((close_ms // 86400000) + 3) % 7)}
