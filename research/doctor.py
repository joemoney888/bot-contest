"""Ami's self-check, run before every search cycle. It answers three questions from Ami's own trading data and acts within a small, safe action space:
1. Which templates have any gross edge (before costs) on train+validation data? Dead templates get less search effort (never zero, so nothing is lost for good).
2. Is any current candidate trustworthy? Flags: validation far above training, holdout not positive, too few forward trades.
3. Is there anything worth trading at all? If not, the verdict is FLAT: stay out. Ami never promotes itself to real money.
Writes out/policy.json (template weights used by search.py) and out/doctor.md (what it found and what it changed). Train and validation data only for the
template check; the holdout and forward columns are never used to rank, only to flag."""
import json, math, os, random, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as se, templates as tp, backtest as bt, gate

POLICY = os.path.join(se.OUT, "policy.json")
REPORT = os.path.join(se.OUT, "doctor.md")
SAMPLES = 12            # random genomes per template
GROSS_EDGE = 0.03       # mean gross R/trade needed to call a template alive
FORWARD_MIN = 30


def template_health(U, cut, seed=0):
    random.seed(seed)
    res = {}
    for tpl in tp.TEMPLATES:
        G, N = [], []
        for _ in range(SAMPLES):
            g = {"tpl": tpl, "p": {k: se.rand_param(v) for k, v in tp.space(tpl).items()}}
            a, b = [], []
            for d in U.values():
                side, stop, td = tp.signals_full(tpl, d, g["p"])
                args = (d["t"], d["o"], d["h"], d["l"], d["c"], side, stop, g["p"]["tgt"], int(g["p"]["hold"]))
                a += [r for t, r in bt.simulate(*args, 0.0, td, g["p"].get("be_at", 0.0), g["p"].get("trail", 0.0), se.COST_CAP) if t < cut[1]]
                b += [r for t, r in bt.simulate(*args, d["spread"], td, g["p"].get("be_at", 0.0), g["p"].get("trail", 0.0), se.COST_CAP) if t < cut[1]]
            if len(b) >= 50:
                G.append(float(np.mean(a))); N.append(float(np.mean(b)))
        res[tpl] = {"n": len(G), "gross": round(float(np.mean(G)), 4) if G else 0.0, "net": round(float(np.mean(N)), 4) if N else 0.0,
                    "gross_best": round(max(G), 4) if G else 0.0}
    return res


def weights(health):
    w = {}
    for tpl, h in health.items():
        w[tpl] = 2.0 if h["gross"] >= GROSS_EDGE else (1.0 if h["gross_best"] >= 2 * GROSS_EDGE else 0.3)
    return w


def audit(x):
    """Flags for one leaderboard entry (a dict from population.json)."""
    f = []
    tr, va, ho = x["train"]["mean"], x["val"]["mean"], x["hold"]["mean"]
    if va > 3 * max(tr, 0.05):
        f.append("validation far above train (luck pattern)")
    if x["hold"]["n"] >= 30 and ho <= 0:
        f.append("holdout not positive")
    if x["hold"]["n"] < 30:
        f.append("holdout too small (n=%d)" % x["hold"]["n"])
    return f


def forward_counts():
    """{strategy short hash: number of forward trades} from out/forward_trades.csv (empty if absent)."""
    import csv
    p = os.path.join(se.OUT, "forward_trades.csv"); c = {}
    try:
        for r in csv.DictReader(open(p)):
            c[r["strategy"]] = c.get(r["strategy"], 0) + 1
    except Exception:
        pass
    return c


def make_verdict(good, tested, fwd, health):
    """FLAT when nothing passes the screening flags. Otherwise an UNPROVEN message: the flags are a screen, not evidence of edge."""
    if not good:
        return "FLAT: no candidate passes the audit, so Ami would stay out"
    need_t = math.sqrt(2 * math.log(max(int(tested), 3)))
    best = max(fwd.values()) if fwd else 0
    alive = [t for t, h in health.items() if h["gross"] >= GROSS_EDGE]
    return ("NO PROVEN EDGE: %d candidate(s) pass the screening flags only. Screening flags are not evidence of edge. %d strategies tested, so an in-sample result needs |t| of about %.1f; "
            "most forward trades for any candidate: %d of the %d needed; templates with gross edge >= %.2f R: %s. Ami would stay out." % (
                good, int(tested), need_t, best, FORWARD_MIN, GROSS_EDGE, ", ".join(alive) if alive else "none"))


def run():
    U = se.load_universe("H1")
    if not U:
        print("doctor: no data"); return 1
    cut = se.segments(U)
    health = template_health(U, cut)
    w = weights(health)
    try:
        st = json.load(open(se.POP)) if os.path.exists(se.POP) else {}
    except Exception:
        st = {}
    top = st.get("top", []) if st.get("version") == se.VERSION else []
    rows, good, gate_rows = [], 0, []
    for k, x in enumerate(top[:10]):
        f = audit(x)
        if k < 5:                                   # random-timing test and stay-out switch (about 15 s each)
            try:
                ev = gate.evaluate_candidate(U, x["g"], cut)
                if not (ev["mean_ho"] > 0 and ev["beats_null"]):
                    f.append("holdout %+.3f R does not beat random timing (null 97.5th %+.3f)" % (ev["mean_ho"], ev["null_p975"]))
                gate_rows.append((x["g"]["tpl"], ev))
            except Exception as e:                  # a failed side-check must not stop the cycle
                f.append("gate check failed: %s" % e)
        good += (not f)
        rows.append((x["g"]["tpl"], x["train"]["mean"], x["val"]["mean"], x["hold"]["n"], x["hold"]["mean"], f))
    verdict = make_verdict(good, st.get("tested", 0), forward_counts(), health)
    alive = [t for t, h in health.items() if h["gross"] >= GROSS_EDGE]
    L = ["# Ami doctor (%s UTC)" % time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "", "**Verdict: %s**" % verdict, "",
         "## Does any template earn before costs? (train+validation, cost gate %.2f R, %d random settings each)" % (se.COST_CAP, SAMPLES), "",
         "| template | gross R/trade | net R/trade | best gross | search weight |", "|---|---|---|---|---|"]
    L += ["| %s | %+.3f | %+.3f | %+.3f | %.1f |" % (t, h["gross"], h["net"], h["gross_best"], w[t]) for t, h in sorted(health.items(), key=lambda kv: -kv[1]["gross"])]
    L += ["", "Templates with gross edge >= %.2f R: %s" % (GROSS_EDGE, ", ".join(alive) if alive else "none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.")]
    L += ["", "## Candidate audit (top 10)", "", "| template | train | val | holdout n | holdout | flags |", "|---|---|---|---|---|---|"]
    L += ["| %s | %+.3f | %+.3f | %d | %+.3f | %s |" % (a, b, c, d, e, "; ".join(f) or "none") for a, b, c, d, e, f in rows] or ["| (no candidates yet) | | | | | |"]
    if gate_rows:
        L += ["", "## Stay-out switch and shadow ledger (top 5; gate ON when last %d completed shadow trades average >= %+.2f R, OFF below %+.2f R)" % (gate.N_WIN, gate.ON_R, gate.OFF_R), "",
              "| template | shadow trades | ON % of time | mean R ungated | mean R gated | days >= 0R ungated | days >= 0R gated | max DD ungated | max DD gated |", "|---|---|---|---|---|---|---|---|---|"]
        L += ["| %s | %d | %.0f | %+.3f | %+.3f | %.0f%% | %.0f%% | %.1f | %.1f |" % (t, e["n"], 100 * e["gate_on_frac"], e["ungated_mean"], e["gated_mean"], 100 * e["pos_days_ungated"], 100 * e["pos_days_gated"], e["dd_ungated"], e["dd_gated"]) for t, e in gate_rows]
        L += ["", "These columns cover the whole window, including the data each candidate was selected on, so a good gated number here is NOT evidence. Evidence is only the holdout and forward columns."]
    try:
        import freshness, collect as cl
        fr = freshness.assess_universe(list(U), freshness.now_ms(), "H1", cl.read_bars)
        L += ["", "## Data freshness"] + freshness.describe(fr)
    except Exception as e:
        L += ["", "## Data freshness", "Not assessed (%s)." % type(e).__name__]
    L += ["", "## What the doctor changed", "- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).",
          "- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff."]
    os.makedirs(se.OUT, exist_ok=True)
    json.dump({"made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "weights": w, "health": health, "verdict": verdict}, open(POLICY, "w"), indent=1)
    open(REPORT, "w").write("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(run())
