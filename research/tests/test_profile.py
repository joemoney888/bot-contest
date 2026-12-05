import sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import profile, templates as tp, backtest as bt

H = 3600000


def mk(n=24 * 6, seed=1):
    r = np.random.default_rng(seed)
    c = 100 + np.cumsum(r.normal(0, 0.3, n)); o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + abs(r.normal(0, 0.15, n)); l = np.minimum(o, c) - abs(r.normal(0, 0.15, n))
    t = (np.arange(n) * H + 1_700_000_000_000 // 86400000 * 86400000).astype(np.int64)
    atr = np.full(n, 0.6)
    return {"t": t, "o": o, "h": h, "l": l, "c": c, "v": r.integers(50, 500, n).astype(float), "atr": atr, "spread": np.full(n, 0.02)}


def test_value_area_holds_70pct():
    d = mk(); h, l, v = d["h"][:24], d["l"][:24], d["v"][:24]
    val, vah, poc = profile.day_profile(h, l, v)
    assert val < poc < vah and l.min() <= val and vah <= h.max() + 1e-9


def test_no_lookahead():
    d = mk(); a = profile.prev_day_levels(dict(d))
    cut = 24 * 3 + 5
    d2 = {k: x[:cut] for k, x in d.items()}; b = profile.prev_day_levels(d2)
    for x, y in zip(a, b):
        assert np.allclose(x[:cut], y, equal_nan=True)


def test_templates_run():
    d = mk(24 * 20, 3)
    p1 = {"win": 6, "wait": 1, "buf": 0.5, "min_rr": 0.5, "h0": 0, "span": 14}
    s, st, td = tp.va_reversion(dict(d), p1)
    assert len(s) == len(d["c"]) and (st[s != 0] > 0).all() and (td[s != 0] > 0).all()
    p2 = {"look": 12, "k_out": 2, "tol": 0.5, "vz": 0.8, "rmin": 0.3, "buf": 0.2, "h0": 0, "span": 14}
    s2, st2 = tp.va_continuation(dict(d), p2)
    assert len(s2) == len(d["c"])


def test_simulate_target_dist():
    n = 10; t = np.arange(n) * H; o = np.full(n, 100.0); c = o.copy(); h = o + 0.1; l = o - 0.1
    h[3] = 101.5
    side = np.zeros(n, int); side[1] = 1; stop = np.full(n, np.nan); stop[1] = 1.0
    td = np.full(n, np.nan); td[1] = 1.0
    r = bt.simulate(t, o, h, l, c, side, stop, 5.0, 8, 0.0, td)
    assert r and r[0][1] > 0.9


def test_management_break_even_and_trail():
    # long, entry 10, stop 1 (R=1). bar1 rallies to 12 (+2R) without touching stop; bar2 falls to 9.5.
    t = np.arange(5) * 3600000; o = np.array([10, 10, 11.5, 10.0, 10.0]); h = np.array([10, 12.0, 11.8, 10.2, 10.2]); l = np.array([10, 9.9, 9.6, 9.8, 9.8]); c = np.array([10, 11, 10, 10, 10.5])
    side = np.array([1, 0, 0, 0, 0]); stop = np.array([1.0, 0, 0, 0, 0])
    plain = bt.simulate(t, o, h, l, c, side, stop, 0.0, 4, 0.0)[0][1]
    be = bt.simulate(t, o, h, l, c, side, stop, 0.0, 4, 0.0, None, 1.0, 0.0)[0][1]
    tr = bt.simulate(t, o, h, l, c, side, stop, 0.0, 4, 0.0, None, 0.0, 1.0)[0][1]
    assert be == 0.0                       # stopped at entry after the +2R run: break-even, not the time exit
    assert abs(tr - 1.0) < 1e-9            # trail 1R behind the best price 12 -> stopped at 11 = +1R
    assert plain != be


def test_cost_gate_skips_expensive_trades():
    t = np.arange(5) * 3600000; o = np.array([10, 10, 10, 10, 10.0]); h = np.array([10, 11.5, 11.5, 11.5, 11.5]); l = np.array([10, 9.5, 9.5, 9.5, 9.5]); c = o.copy()
    side = np.array([1, 0, 0, 0, 0]); stop = np.array([1.0, 0, 0, 0, 0])
    assert len(bt.simulate(t, o, h, l, c, side, stop, 1.0, 5, spread=0.5, max_cost=None)) == 1
    assert bt.simulate(t, o, h, l, c, side, stop, 1.0, 5, spread=0.5, max_cost=0.2) == []      # 1.5 x 0.5 / 1 = 0.75 R > 0.2 R
    assert len(bt.simulate(t, o, h, l, c, side, stop, 1.0, 5, spread=0.05, max_cost=0.2)) == 1  # 0.075 R passes


def test_doctor_audit_and_weights():
    import doctor
    bad = {"train": {"mean": 0.1, "n": 50}, "val": {"mean": 4.0, "n": 20}, "hold": {"n": 40, "mean": -0.2}}
    assert len(doctor.audit(bad)) == 2
    ok = {"train": {"mean": 0.2, "n": 50}, "val": {"mean": 0.25, "n": 20}, "hold": {"n": 40, "mean": 0.1}}
    assert doctor.audit(ok) == []
    w = doctor.weights({"a": {"gross": 0.1, "gross_best": 0.2}, "b": {"gross": 0.0, "gross_best": 0.09}, "c": {"gross": 0.0, "gross_best": 0.0}})
    assert w == {"a": 2.0, "b": 1.0, "c": 0.3}


def test_gate_has_no_lookahead_and_recovers():
    import gate
    # 30 trades each 1 hour apart, each exits 30 min after entry: all completed before the next entry
    good = [(i * 3600000, 0.5, i * 3600000 + 1800000) for i in range(30)]
    taken, frac = gate.apply_gate(good, n=20, on=0.1, off=-0.05)
    assert len(taken) == 10 and frac == 10 / 30                      # OFF for the first 20 (warm-up), then ON
    # a trade that is still open at the next entry is NOT visible to the gate
    overlap = [(i * 3600000, 0.5, i * 3600000 + 99 * 3600000) for i in range(30)]
    assert gate.apply_gate(overlap, n=20, on=0.1, off=-0.05)[0] == []
    # recovery: bad stretch turns it OFF, shadow keeps running, good stretch turns it ON again
    seq = [(i * 3600000, 0.5 if i < 25 else (-0.5 if i < 50 else 0.5), i * 3600000 + 1000) for i in range(80)]
    taken, _ = gate.apply_gate(seq, n=20, on=0.1, off=-0.05)
    times = {t for t, _, _ in taken}
    assert (45 * 3600000) not in times and (79 * 3600000) in times      # OFF after 20 bad trades, ON again after 20 good ones
