"""Shadow ledger, stay-out switch and the random-timing test (paper only).
Shadow ledger: every candidate's trades are simulated ALWAYS, whether or not the gate lets it trade, so the gate can see its own recovery.
Stay-out switch: starts OFF. Turns ON when the mean R of the last N completed shadow trades >= ON_R; turns OFF when it falls below OFF_R. A trade only counts as completed
(visible to the gate) if its EXIT time is before the new trade's entry time, so the gate never sees the future. Taken trades = shadow trades made while ON.
Random-timing test: the candidate's signals are moved to random bars of the same instrument-day (stop and target rescaled by ATR), 200 runs; the candidate must beat the 97.5th percentile
of that null on the holdout. Judge by % of days at or above 0R and worst drawdown, not by trade count."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as se, templates as tp, backtest as bt

N_WIN, ON_R, OFF_R = 20, 0.10, -0.05
NULL_RUNS = 200


def shadow_trades(U, g, rng_signals=None):
    """All shadow trades of a genome: list of (entry_ms, r, exit_ms), time-sorted."""
    out = []; p = g["p"]
    for name, d in U.items():
        side, stop, td = tp.signals_full(g["tpl"], d, p)
        if rng_signals is not None:
            side, stop, td = rng_signals(d, side, stop, td)
        out += bt.simulate(d["t"], d["o"], d["h"], d["l"], d["c"], side, stop, p["tgt"], int(p["hold"]), d["spread"], td,
                           p.get("be_at", 0.0), p.get("trail", 0.0), se.COST_CAP, True)
    return sorted(out)


def apply_gate(trades, n=N_WIN, on=ON_R, off=OFF_R):
    """Returns (taken, on_fraction). Uses only trades whose exit is before the new entry."""
    taken, state = [], False
    for k, (te, r, tx) in enumerate(trades):
        done = [x[1] for x in trades[:k] if x[2] < te][-n:]
        if len(done) >= n:
            m = float(np.mean(done))
            state = (m >= on) if not state else (m >= off)
        if state:
            taken.append((te, r, tx))
    return taken, (len(taken) / len(trades) if trades else 0.0)


def day_stats(trades):
    byday = {}
    for te, r, tx in trades:
        byday[te // 86400000] = byday.get(te // 86400000, 0.0) + r
    if not byday:
        return {"days": 0, "pos_days": 0.0}
    return {"days": len(byday), "pos_days": float(np.mean([v >= 0 for v in byday.values()]))}


def max_dd(trades):
    if not trades:
        return 0.0
    eq = np.cumsum([x[1] for x in sorted(trades)])
    return float((np.maximum.accumulate(eq) - eq).max())


def shuffle_within_days(rng):
    def f(d, side, stop, td):
        day = d["t"] // 86400000; a = d["atr"]; ns = np.zeros_like(side); nst = np.zeros_like(stop, dtype=float)
        ntd = None if td is None else np.full(len(side), np.nan)
        for x in np.unique(day[side != 0]):
            idx = np.where(day == x)[0]; src = idx[side[idx] != 0]
            pool = idx[(idx >= tp.WARMUP) & np.isfinite(a[idx]) & (a[idx] > 0)]
            if len(pool) < len(src):
                continue
            dst = rng.choice(pool, size=len(src), replace=False)
            for s_, d_ in zip(src, dst):
                if not (np.isfinite(a[s_]) and a[s_] > 0):
                    continue
                ns[d_] = side[s_]; nst[d_] = stop[s_] / a[s_] * a[d_]
                if ntd is not None and np.isfinite(td[s_]):
                    ntd[d_] = td[s_] / a[s_] * a[d_]
        return ns, nst, ntd
    return f


def random_timing_null(U, g, cut_ms, runs=NULL_RUNS, seed=1):
    rng = np.random.default_rng(seed); means = []
    for _ in range(runs):
        tr = [x[1] for x in shadow_trades(U, g, shuffle_within_days(rng)) if x[0] >= cut_ms]
        means.append(float(np.mean(tr)) if tr else 0.0)
    return np.array(means)


def evaluate_candidate(U, g, cut):
    tr = shadow_trades(U, g); ho = [x for x in tr if x[0] >= cut[1]]
    taken, on_frac = apply_gate(tr); taken_ho = [x for x in taken if x[0] >= cut[1]]
    null = random_timing_null(U, g, cut[1])
    mean_ho = float(np.mean([x[1] for x in ho])) if ho else 0.0
    return {"n": len(tr), "n_ho": len(ho), "mean_ho": mean_ho, "null_p975": float(np.percentile(null, 97.5)), "beats_null": bool(ho) and mean_ho > float(np.percentile(null, 97.5)),
            "gate_on_frac": on_frac, "gated_n": len(taken), "gated_mean": float(np.mean([x[1] for x in taken])) if taken else 0.0, "ungated_mean": float(np.mean([x[1] for x in tr])) if tr else 0.0,
            "pos_days_ungated": day_stats(tr)["pos_days"], "pos_days_gated": day_stats(taken)["pos_days"], "dd_ungated": max_dd(tr), "dd_gated": max_dd(taken), "gated_ho_n": len(taken_ho)}
