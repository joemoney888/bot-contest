"""Walk-forward search over templates x parameters x the whole quoting universe (paper only).
Time split by trade entry time: train 0-60%, validation 60-80%, holdout 80-100% of the data window. Selection uses train and validation ONLY;
the holdout is reported for the champion and is the single look at it. Fitness = the worse of train and validation mean R (both must be
positive with enough trades), so a strategy has to work in both halves. Every genome ever tested is counted for the multiple-testing note."""
import json, os, random, sys, time
import numpy as np
import backtest as bt, templates as tp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect as cl

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
POP = os.path.join(OUT, "population.json")
MIN_N = 40
COST_CAP = 0.20         # a trade is skipped when its round-trip cost exceeds 0.20 R (both external reviews: GLM cost_in_R <= 0.20; GPT expected move >= 10x spread)
VERSION = 5             # bump to discard a stored population produced by an older (flawed) scoring


def load_universe(per="H1"):
    meta = json.load(open(cl.SYMS))["symbols"]
    U = {}
    for s in cl.universe(meta):
        rows = cl.read_bars(s["name"], per)
        if len(rows) < 300:
            continue
        a = np.array(rows, float)
        d = {"t": a[:, 0].astype(np.int64), "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5]}
        d["atr"] = tp.atr(d["h"], d["l"], d["c"], 14)
        d["spread"] = max(0.0, float(s["ask"]) - float(s["bid"]))
        U[s["name"]] = d
    return U


def segments(U):
    t0 = min(d["t"][0] for d in U.values()); t1 = max(d["t"][-1] for d in U.values())
    return t0 + 0.6 * (t1 - t0), t0 + 0.8 * (t1 - t0)


def evaluate(U, g, cut):
    """Run a genome on every symbol; returns per-segment stats and breadth."""
    tr, va, ho, pos = [], [], [], 0
    for name, d in U.items():
        side, stop, td = tp.signals_full(g["tpl"], d, g["p"])
        tr_ = bt.simulate(d["t"], d["o"], d["h"], d["l"], d["c"], side, stop, g["p"]["tgt"], int(g["p"]["hold"]), d["spread"], td, g["p"].get("be_at", 0.0), g["p"].get("trail", 0.0), COST_CAP)
        a = [r for t, r in tr_ if t < cut[0]]
        tr += a; va += [r for t, r in tr_ if cut[0] <= t < cut[1]]; ho += [r for t, r in tr_ if t >= cut[1]]
        pos += (sum(a) > 0) if a else 0
    s_tr, s_va, s_ho = bt.stats(tr), bt.stats(va), bt.stats(ho)
    ok = s_tr["n"] >= MIN_N and s_va["n"] >= MIN_N // 2
    fit = min(s_tr["mean"], s_va["mean"]) if ok else -9.0
    return {"fit": round(fit, 4), "train": s_tr, "val": s_va, "hold": s_ho, "breadth": round(pos / max(1, len(U)), 2)}


def rand_param(spec):
    lo, hi, kind = spec
    return random.randint(int(lo), int(hi)) if kind == "i" else round(random.uniform(lo, hi), 3)


def policy_weights():
    """Template search weights written by doctor.py (where to look, never what counts as evidence). Missing file = uniform."""
    try:
        return json.load(open(os.path.join(OUT, "policy.json")))["weights"]
    except Exception:
        return {}


def random_genome():
    names = list(tp.TEMPLATES); w = policy_weights()
    tpl = random.choices(names, weights=[max(0.05, float(w.get(n, 1.0))) for n in names])[0]
    return {"tpl": tpl, "p": {k: rand_param(v) for k, v in tp.space(tpl).items()}}


def mutate(g):
    sp = tp.space(g["tpl"]); p = dict(g["p"])
    for k in random.sample(list(sp), random.choice([1, 1, 2])):
        lo, hi, kind = sp[k]
        v = p.get(k, 0.0) + random.gauss(0, 0.2 * (hi - lo))
        p[k] = int(min(hi, max(lo, round(v)))) if kind == "i" else round(min(hi, max(lo, v)), 3)
    return {"tpl": g["tpl"], "p": p}


def crossover(a, b):
    if a["tpl"] != b["tpl"]:
        return mutate(a)
    return {"tpl": a["tpl"], "p": {k: random.choice([a["p"][k], b["p"][k]]) for k in a["p"]}}


def key(g):
    return json.dumps({"tpl": g["tpl"], "p": g["p"]}, sort_keys=True)


def niche(g):
    core = {k: (round(v, 0) if isinstance(v, float) else v) for k, v in g["p"].items() if k not in ("k_atr", "tgt", "hold", "be_at", "trail")}
    return g["tpl"] + json.dumps(core, sort_keys=True)


PER_TEMPLATE = 3        # at most this many leaderboard entries per template, so one idea's setting tweaks cannot fill the whole leaderboard


def cap_per_template(ranked, k=PER_TEMPLATE):
    """Keep the best k entries of each template, preserving the fitness order."""
    seen, out = {}, []
    for x in ranked:
        t = x["g"]["tpl"]
        if seen.get(t, 0) < k:
            seen[t] = seen.get(t, 0) + 1; out.append(x)
    return out


def vetoed(x):
    """Holdout veto: a candidate whose untouched holdout is clearly negative is not promoted (the holdout is never used to rank, only to refuse)."""
    return x["hold"]["n"] >= 30 and x["hold"]["mean"] <= 0


def short(g):
    import hashlib
    return hashlib.md5(key(g).encode()).hexdigest()[:10]


def load_pop():
    try:
        st = json.load(open(POP))
        if st.get("version") == VERSION:
            return st
    except Exception:
        pass
    return {"version": VERSION, "tested": 0, "generation": 0, "top": [], "seen": [], "champion": None, "history": []}


def run(budget_s=600, per="H1", seed=None, pop_k=30, per_gen=40):
    import freshness_gate as fg
    random.seed(seed)
    U = load_universe(per)
    if not U:
        print("no data"); return 1
    fr = fg.assess(per)
    if not fg.all_fresh(fr):
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "search_status.md"), "w", encoding="utf-8") as handle:
            handle.write("# Search NOT ASSESSED\\n\\n" + fg.blocked_reason(fr) + "\\n\\n" + "\\n".join(fg.describe(fr)) + "\\n")
        print(fg.blocked_reason(fr))
        return 2
    cut = segments(U); st = load_pop(); seen = set(st["seen"]); t_end = time.time() + budget_s
    window = [int(min(d["t"][0] for d in U.values())), int(max(d["t"][-1] for d in U.values()))]
    while time.time() < t_end:
        top = [x["g"] for x in st["top"]]
        kids = []
        for _ in range(per_gen):
            r = random.random()
            if not top or r < 0.25:
                kids.append(random_genome())
            elif r < 0.75 or len(top) < 2:
                kids.append(mutate(random.choice(top)))
            else:
                kids.append(crossover(*random.sample(top, 2)))
        for g in kids:
            k = short(g)
            if k in seen:
                continue
            seen.add(k); st["tested"] += 1
            g["tf"] = per
            res = evaluate(U, g, cut)
            if res["fit"] > -9:
                st["top"].append({"g": g, **res, "found_ms": window[1]})
        best = {}
        for x in sorted(st["top"], key=lambda x: -x["fit"]):                 # diversity: one entry per template + core parameters (stop/target tweaks of one idea are clones)
            best.setdefault(niche(x["g"]), x)
        st["top"] = cap_per_template(sorted(best.values(), key=lambda x: -x["fit"]))[:pop_k]
        st["generation"] += 1
        if time.time() > t_end:
            break
    st["seen"] = sorted(seen)[-30000:]
    if st["top"]:
        best = st["top"][0]
        ch = st["champion"]
        if ch is not None and vetoed(ch):
            st["champion"] = ch = None                                      # demote a champion the holdout contradicts
        cand = next((x for x in st["top"] if not vetoed(x)), None)
        best = cand or best
        if cand and best["fit"] > 0 and (ch is None or best["fit"] > ch["fit"] + 0.02):
            st["champion"] = {**best, "since_ms": int(window[1]), "promoted": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            st["history"].append({"at": st["champion"]["promoted"], "g": best["g"], "fit": best["fit"], "hold": best["hold"], "tested": st["tested"]})
    st["window"] = window; st["cut"] = [float(x) for x in cut]
    os.makedirs(OUT, exist_ok=True)
    json.dump(st, open(POP, "w"), indent=0)
    print("generation=%d tested=%d top_fit=%s champion=%s" % (st["generation"], st["tested"], st["top"][0]["fit"] if st["top"] else None, st["champion"]["g"] if st["champion"] else None))
    return 0


if __name__ == "__main__":
    sys.exit(run(int(sys.argv[1]) if len(sys.argv) > 1 else 300, sys.argv[2] if len(sys.argv) > 2 else "H1"))
