import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import backtest as bt, templates as tp
from test_research import series


def old_simulate(t, o, h, l, c, side, stop, target_mult, hold, spread, target_dist=None, be_at=0.0, trail=0.0, max_cost=None, with_exit=False):
    """Verbatim copy of backtest.simulate as it was before the detail option existed (reference for the equivalence test)."""
    n = len(c); trades = []; i = 0
    while i < n - 2:
        s = side[i]
        if s == 0 or not (stop[i] > 0) or not np.isfinite(stop[i]):
            i += 1; continue
        if max_cost is not None and bt.SPREAD_BUFFER * spread / stop[i] > max_cost:
            i += 1; continue
        entry = o[i + 1]; sd = stop[i]
        sl = entry - s * sd
        if target_dist is not None and np.isfinite(target_dist[i]) and target_dist[i] > 0:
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
            if be_at >= 0.3 or trail >= 0.5:
                best = max(best, hi) if s == 1 else min(best, lo)
                fav = s * (best - entry) / sd
                if be_at >= 0.3 and fav >= be_at:
                    sl = max(sl, entry) if s == 1 else min(sl, entry)
                if trail >= 0.5 and fav >= trail:
                    sl = max(sl, best - trail * sd) if s == 1 else min(sl, best + trail * sd)
            j += 1
        if exit_px is None:
            j = last; exit_px = c[j]
        r = (s * (exit_px - entry) - spread * bt.SPREAD_BUFFER) / sd
        trades.append((int(t[i + 1]), float(r), int(t[j])) if with_exit else (int(t[i + 1]), float(r)))
        i = j + 1
    return trades


def test_detail_option_does_not_change_trades_for_every_template_and_many_settings():
    """Equivalence: the returned trades are byte-identical to the pre-change simulator, with and without detail, over random series and parameters."""
    import random
    rnd = random.Random(5); checked = 0
    for seed in range(6):
        d = series(500, seed)
        for tpl in ("donchian", "ema_cross", "rsi_rev", "momentum", "tod", "orb"):
            for _ in range(4):
                g = {k: (rnd.randint(int(lo), int(hi)) if kind == "i" else rnd.uniform(lo, hi)) for k, (lo, hi, kind) in tp.space(tpl).items()}
                side, stop, td = tp.signals_full(tpl, d, g)
                args = (d["t"], d["o"], d["h"], d["l"], d["c"], side, stop, g["tgt"], int(g["hold"]), 0.05, td, g.get("be_at", 0.0), g.get("trail", 0.0), 0.2)
                want = old_simulate(*args)
                det = []
                got_plain = bt.simulate(*args)
                got_detail = bt.simulate(*args, False, det, 3600000)
                assert got_plain == want and got_detail == want
                assert len(det) == len(want)
                assert [(x["entry_ms"], x["r"]) for x in det] == [(a, b) for a, b in want]
                checked += len(want)
    assert checked > 50


def test_detail_record_contents_and_exit_reasons():
    n = 40
    t = (np.arange(n) * 3600000 + 1_700_000_000_000).astype(np.int64)
    c = np.full(n, 100.0); o = c.copy(); h = c + 0.1; l = c - 0.1
    side = np.zeros(n, int); stop = np.zeros(n); side[5] = 1; stop[5] = 1.0
    h[8] = 102.5                                                           # target 2R hit on bar 8
    det = []; tr = bt.simulate(t, o, h, l, c, side, stop, 2.0, 10, 0.0, None, 0.0, 0.0, None, False, det, 3600000)
    assert det[0]["exit_reason"] == "target" and det[0]["exit_index"] == 8 and abs(det[0]["r"] - 2.0) < 1e-9
    assert det[0]["signal_close_ms"] == det[0]["signal_open_ms"] + 3600000 == det[0]["entry_ms"]
    h2 = c + 0.1; l2 = c - 0.1; l2[7] = 98.0                              # stop hit
    det = []; bt.simulate(t, o, h2, l2, c, side, stop, 2.0, 10, 0.0, None, 0.0, 0.0, None, False, det)
    assert det[0]["exit_reason"] == "stop" and det[0]["signal_close_ms"] is None
    det = []; bt.simulate(t, o, c + 0.1, c - 0.1, c, side, stop, 2.0, 10, 0.0, None, 0.0, 0.0, None, False, det)
    assert det[0]["exit_reason"] == "time" and det[0]["hold_bars"] == 10


def test_data_end_before_hold_elapsed_is_flagged_not_a_finished_trade():
    n = 12
    t = (np.arange(n) * 3600000 + 1_700_000_000_000).astype(np.int64)
    c = np.full(n, 100.0); side = np.zeros(n, int); stop = np.zeros(n); side[8] = 1; stop[8] = 1.0
    det = []; bt.simulate(t, c, c + 0.1, c - 0.1, c, side, stop, 2.0, 30, 0.0, None, 0.0, 0.0, None, False, det)
    assert det and det[0]["exit_reason"] == "data_end" and det[0]["exit_index"] == n - 1
