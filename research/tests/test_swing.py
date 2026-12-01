import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import swing, templates as tp
from test_research import series


def stair(n=120):
    """Clear uptrend with pullbacks: rises 6, falls 3, repeat."""
    c = [100.0]
    for i in range(n):
        c.append(c[-1] + (1.0 if (i % 9) < 6 else -1.0))
    c = np.array(c); h = c + 0.3; l = c - 0.3
    return h, l, c


def test_uptrend_detected_and_level_below_price():
    h, l, c = stair()
    tr, lev = swing.swing_state(h, l, c, 2)
    assert tr[-1] == 1 and tr[:10].max() <= 1
    assert np.isfinite(lev[-1]) and lev[-1] < c[-1]


def test_downtrend_mirror():
    h, l, c = stair(); tr, lev = swing.swing_state(-l, -h, -c, 2)        # mirrored series
    assert tr[-1] == -1


def test_swing_state_no_lookahead():
    h, l, c = stair(); full, _ = swing.swing_state(h, l, c, 2)
    for cut in (40, 63, 90):
        part, _ = swing.swing_state(h[:cut], l[:cut], c[:cut], 2)
        assert (full[:cut] == part).all()


def test_htf_map_no_lookahead():
    d = series(600, seed=4); full_t, full_l = swing.htf_map(dict(d), 3)
    cut = 400; d2 = {k: d[k][:cut] for k in ("t", "o", "h", "l", "c")}
    part_t, part_l = swing.htf_map(d2, 3)
    assert (full_t[:cut - 4] == part_t[:cut - 4]).all()


def test_retest_and_filter_run_and_respect_warmup():
    d = series(800, seed=5)
    p = {k: (lo + hi) / 2 for k, (lo, hi, kind) in tp.space("swing_retest").items()}
    p = {k: (int(v) if tp.space("swing_retest")[k][2] == "i" else v) for k, v in p.items()}
    side, stop = tp.signals("swing_retest", d, p)
    assert not side[:tp.WARMUP].any() and len(side) == len(d["c"])
    q = {k: (lo + hi) / 2 for k, (lo, hi, kind) in tp.space("donchian").items()}
    q = {k: (int(v) if tp.space("donchian")[k][2] == "i" else v) for k, v in q.items()}; q["htf"] = 1; q["n"] = 20
    s1, _ = tp.signals("donchian", d, q); q["htf"] = 0; s0, _ = tp.signals("donchian", d, q)
    assert (s1 != 0).sum() <= (s0 != 0).sum()
