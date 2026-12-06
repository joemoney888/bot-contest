import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import options_gex_study as gs
from datetime import date, timedelta


def rows_from(close, gamma):
    d0 = date(2025, 6, 2); out = []; d = d0
    for c, g in zip(close, gamma):
        while d.weekday() > 4:
            d += timedelta(days=1)
        out.append({"date": d.isoformat(), "close": c, "net_gamma_usd": g}); d += timedelta(days=1)
    return out


def test_build_alignment_no_lookahead():
    rng = np.random.default_rng(0); close = 100 * np.exp(np.cumsum(rng.normal(0, .01, 120))); g = rng.normal(0, 1, 120)
    G, V, Y, D = gs.build(rows_from(close, g))
    r = 100 * np.diff(np.log(close))                                         # r[i-1] is the return on day i
    t = 20; assert abs(V[0] - np.abs(r[t - 20:t]).mean()) < 1e-9             # trailing 20 returns end on day t
    assert abs(Y[0] - abs(r[t])) < 1e-9 and G[0] == g[t]                     # target is the NEXT day's return, G is day t's value


def test_pure_noise_fails_and_planted_effect_passes():
    rng = np.random.default_rng(1); n = 400
    g = rng.normal(0, 1, n); ret = rng.normal(0, 1, n); close = 100 * np.exp(np.cumsum(ret / 100))
    res = gs.analyse(*gs.build(rows_from(close, g)))
    assert res["PASS"] is False
    ret2 = np.empty(n); ret2[0] = rng.normal(0, 1)
    for i in range(1, n):
        ret2[i] = rng.normal(0, 1.8 if g[i - 1] < 0 else 0.8)                  # day i return is bigger after a negative-gamma day i-1
    close2 = 100 * np.exp(np.cumsum(ret2 / 100)); res2 = gs.analyse(*gs.build(rows_from(close2, g)))
    assert res2["c"] > 0.3 and res2["rules"]["c_positive_in_both_halves"]


def test_gap_in_dates_breaks_returns():
    full = rows_from(100 * np.ones(60), np.ones(60))
    n_full = len(gs.build(full)[2])
    cut = full[:30] + full[45:]                                              # a three-week hole in the middle: the return across it is invalid
    assert len(gs.build(cut)[2]) < n_full - 15
