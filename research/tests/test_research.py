import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import backtest as bt, templates as tp


def series(n=400, seed=1):
    r = np.random.RandomState(seed); c = 100 + np.cumsum(r.randn(n) * 0.5)
    o = np.concatenate([[c[0]], c[:-1]]); h = np.maximum(o, c) + r.rand(n) * 0.3; l = np.minimum(o, c) - r.rand(n) * 0.3
    t = (np.arange(n) * 3600000 + 1_700_000_000_000).astype(np.int64)
    d = {"t": t, "o": o, "h": h, "l": l, "c": c}; d["atr"] = tp.atr(h, l, c, 14)
    return d


def test_stop_hit_first_is_minus_one_plus_cost():
    t = np.arange(5) * 3600000; o = np.array([10, 10, 10, 10, 10.0]); h = np.array([10, 12, 12, 12, 12.0]); l = np.array([10, 8, 8, 8, 8.0]); c = o.copy()
    side = np.array([1, 0, 0, 0, 0]); stop = np.array([1.0, 0, 0, 0, 0])
    r = bt.simulate(t, o, h, l, c, side, stop, 1.0, 5, spread=0.0)
    assert r[0][1] == -1.0                                            # stop and target both inside the bar: stop first


def test_target_hit_and_spread_cost():
    t = np.arange(5) * 3600000; o = np.array([10, 10, 10, 10, 10.0]); h = np.array([10, 11.5, 11.5, 11.5, 11.5]); l = np.array([10, 9.5, 9.5, 9.5, 9.5]); c = o.copy()
    side = np.array([1, 0, 0, 0, 0]); stop = np.array([1.0, 0, 0, 0, 0])
    (tt, r), = bt.simulate(t, o, h, l, c, side, stop, 1.0, 5, spread=0.1)
    assert abs(r - (1.0 - 0.1 * bt.SPREAD_BUFFER)) < 1e-9


def test_no_lookahead_in_templates():
    d = series(); cut = 300
    for name in tp.TEMPLATES:
        p = {k: (lo + hi) / 2 for k, (lo, hi, kind) in tp.space(name).items()}
        p = {k: (int(v) if tp.space(name)[k][2] == "i" else v) for k, v in p.items()}
        full, _ = tp.signals(name, d, p)
        d2 = {k: d[k][:cut] for k in ("t", "o", "h", "l", "c")}; d2["atr"] = tp.atr(d2["h"], d2["l"], d2["c"], 14)
        part, _ = tp.signals(name, d2, p)
        assert (full[:cut - 1] == part[:cut - 1]).all(), name


def test_stats_empty_and_t():
    assert bt.stats([])["n"] == 0
    assert bt.stats([1, 1, -1, 1])["mean"] == 0.5


def test_warmup_zeroed():
    d = series()
    for name in tp.TEMPLATES:
        p = {k: (lo + hi) / 2 for k, (lo, hi, kind) in tp.space(name).items()}
        p = {k: (int(v) if tp.space(name)[k][2] == "i" else v) for k, v in p.items()}
        side, _ = tp.signals(name, d, p)
        assert not side[:tp.WARMUP].any(), name
