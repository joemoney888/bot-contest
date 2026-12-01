"""Strategy templates. Each template maps (arrays, params) -> (side, stop) arrays evaluated at bar closes, plus exit settings in params.
Parameter spaces are (low, high, kind). Nothing here sees the future: every value at bar i uses bars <= i."""
import numpy as np
import swing

HOUR_MS = 3600000


def ema(x, n):
    a = 2.0 / (n + 1); out = np.empty_like(x, dtype=float); acc = x[0]
    for i, v in enumerate(x):
        acc = a * v + (1 - a) * acc; out[i] = acc
    return out


def atr(h, l, c, n=14):
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    out = np.empty_like(tr); acc = tr[:n].mean() if len(tr) >= n else tr.mean()
    for i, v in enumerate(tr):
        acc = (acc * (n - 1) + v) / n if i >= n else acc; out[i] = acc
    return out


def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0)
    au, ad = ema(up, 2 * n - 1), ema(dn, 2 * n - 1)
    return 100 - 100 / (1 + au / np.maximum(ad, 1e-12))


def roll(x, n, fn):
    out = np.full(len(x), np.nan)
    if len(x) > n:
        w = np.lib.stride_tricks.sliding_window_view(x, n)
        out[n:] = fn(w[:-1], axis=1)                     # window of the n bars BEFORE bar i
    return out


COMMON = {"k_atr": (0.8, 4.0, "f"), "tgt": (0.0, 4.0, "f"), "hold": (3, 60, "i"), "fade": (0, 1, "i"),
          "htf": (0, 1, "i"), "htf_w": (2, 6, "i")}          # htf=1: only trade with the 4-hour major-swing trend (swing.py)


def donchian(a, p):
    c, h, l, A = a["c"], a["h"], a["l"], a["atr"]
    hi, lo = roll(h, p["n"], np.max), roll(l, p["n"], np.min)
    side = np.zeros(len(c), int)
    side[c > hi] = 1; side[c < lo] = -1
    return side, p["k_atr"] * A


def ema_cross(a, p):
    c = a["c"]; f, s = ema(c, p["fast"]), ema(c, max(p["slow"], p["fast"] + 1))
    d = np.sign(f - s); side = np.zeros(len(c), int)
    side[1:] = np.where(d[1:] != d[:-1], d[1:], 0).astype(int)
    return side, p["k_atr"] * a["atr"]


def rsi_rev(a, p):
    r = rsi(a["c"], p["n"]); side = np.zeros(len(r), int)
    side[(r < p["lo"])] = 1; side[(r > 100 - p["lo"])] = -1                 # oversold -> long (fade=0 means this natural reading)
    return side, p["k_atr"] * a["atr"]


def momentum(a, p):
    c, A = a["c"], a["atr"]; n = p["n"]; side = np.zeros(len(c), int)
    ch = np.full(len(c), np.nan); ch[n:] = c[n:] - c[:-n]
    with np.errstate(invalid="ignore"):
        z = ch / np.maximum(A, 1e-12)
        side[z > p["thr"]] = 1; side[z < -p["thr"]] = -1
    return side, p["k_atr"] * A


def tod(a, p):
    hr = (a["t"] // HOUR_MS) % 24; side = np.zeros(len(hr), int)
    tr = np.sign(a["c"] - ema(a["c"], p["trend"]))
    side[hr == p["hour"]] = tr[hr == p["hour"]].astype(int)
    return side, p["k_atr"] * a["atr"]


def orb(a, p):
    t, h, l, c = a["t"], a["h"], a["l"], a["c"]; day = t // 86400000; hr = (t // HOUR_MS) % 24
    side = np.zeros(len(c), int); cur, hi, lo, done = None, -1e18, 1e18, False
    for i in range(len(c)):
        if day[i] != cur:
            cur, hi, lo, done = day[i], -1e18, 1e18, False
        if p["hour"] <= hr[i] < p["hour"] + p["bars"]:
            hi, lo = max(hi, h[i]), min(lo, l[i])
        elif hr[i] >= p["hour"] + p["bars"] and not done and hi > -1e17:
            if c[i] > hi: side[i] = 1; done = True
            elif c[i] < lo: side[i] = -1; done = True
    return side, p["k_atr"] * a["atr"]


def swing_retest(a, p):
    """Video idea: with the HTF trend up, price returns to the last broken HTF swing high (zone), tests it at least twice without a close below,
    and a green candle confirms (mirror for shorts). Stop = beyond the rejection extreme plus a buffer; target comes from the common tgt multiple."""
    trend, level = swing.htf_map(a, p["htf_w"])
    c, o, h, l, A = a["c"], a["o"], a["h"], a["l"], a["atr"]; n = len(c); look = p["look"]
    side = np.zeros(n, int); stop = np.full(n, np.nan)
    for i in range(look, n):
        lv = level[i]
        if trend[i] == 0 or not np.isfinite(lv):
            continue
        tol = p["tol"] * A[i]; w0 = i - look + 1
        if trend[i] == 1 and c[i] > o[i]:
            touch = l[w0:i + 1] <= lv + tol
            if touch.sum() >= 2 and (c[w0:i + 1] >= lv - tol).all() and c[i] > lv:
                side[i] = 1; stop[i] = c[i] - (l[w0:i + 1].min() - p["buf"] * A[i])
        elif trend[i] == -1 and c[i] < o[i]:
            touch = h[w0:i + 1] >= lv - tol
            if touch.sum() >= 2 and (c[w0:i + 1] <= lv + tol).all() and c[i] < lv:
                side[i] = -1; stop[i] = (h[w0:i + 1].max() + p["buf"] * A[i]) - c[i]
    return side, stop


TEMPLATES = {
    "swing_retest": (swing_retest, {"tol": (0.1, 1.5, "f"), "look": (4, 20, "i"), "buf": (0.0, 1.5, "f")}),
    "donchian": (donchian, {"n": (8, 120, "i")}),
    "ema_cross": (ema_cross, {"fast": (3, 40, "i"), "slow": (10, 150, "i")}),
    "rsi_rev": (rsi_rev, {"n": (5, 30, "i"), "lo": (10, 40, "f")}),
    "momentum": (momentum, {"n": (3, 60, "i"), "thr": (0.5, 6.0, "f")}),
    "tod": (tod, {"hour": (0, 23, "i"), "trend": (10, 200, "i")}),
    "orb": (orb, {"hour": (0, 20, "i"), "bars": (1, 4, "i")}),
}


def space(tpl):
    return dict(TEMPLATES[tpl][1], **COMMON)


WARMUP = 150            # bars ignored at the start of every series: EMA/RSI/ATR are not settled yet (found via chart review: a +21 R jump at the left edge)


def signals(tpl, arrays, p):
    side, stop = TEMPLATES[tpl][0](arrays, p)
    side = np.array(side, copy=True)
    if p.get("fade"):
        side = -side
    side[:WARMUP] = 0
    if p.get("htf") and tpl != "swing_retest":                           # trend filter: drop signals against the 4-hour major-swing trend
        trend, _ = swing.htf_map(arrays, p["htf_w"])
        side[side != trend] = 0
    return side, stop
