"""Chart pack for LLM review: one PNG per top contender with (1) equity curve split into train/validation/holdout/forward, (2) R histogram,
(3) mean R by instrument (best and worst), (4) the best and worst trade as price charts. Writes out/charts/*.png and out/charts/REVIEW_PROMPT.md."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as bt, templates as tp, search as se

CH = os.path.join(se.OUT, "charts")


def trades_detail(U, g):
    rows = []
    for name, d in U.items():
        side, stop, td = tp.signals_full(g["tpl"], d, g["p"])
        for t, r in bt.simulate(d["t"], d["o"], d["h"], d["l"], d["c"], side, stop, g["p"]["tgt"], int(g["p"]["hold"]), d["spread"], td, g["p"].get("be_at", 0.0), g["p"].get("trail", 0.0), se.COST_CAP):
            i = int(np.searchsorted(d["t"], t)) - 1
            rows.append({"t": t, "r": r, "sym": name, "i": i, "side": int(side[i]), "stop": float(stop[i])})
    return sorted(rows, key=lambda x: x["t"])


def setup(ax, U, tr, title):
    d = U[tr["sym"]]; i = tr["i"]; lo, hi = max(0, i - 25), min(len(d["c"]), i + 30)
    x = np.arange(lo, hi)
    ax.vlines(x, d["l"][lo:hi], d["h"][lo:hi], lw=0.8, color="#888"); ax.plot(x, d["c"][lo:hi], lw=0.9, color="#1f77b4")
    e = d["o"][i + 1]; ax.axhline(e, color="k", lw=0.8)
    ax.axhline(e - tr["side"] * tr["stop"], color="#d62728", lw=0.8, ls="--"); ax.axvline(i, color="#2ca02c", lw=0.8, ls=":")
    ax.set_title("%s %s %s %+.2fR" % (title, tr["sym"], "long" if tr["side"] > 0 else "short", tr["r"]), fontsize=8); ax.tick_params(labelsize=6)


def one(U, x, rank, st):
    g = x["g"]; T = trades_detail(U, g)
    if not T:
        return None
    cut, found = st["cut"], x.get("found_ms", 0)
    fig, ax = plt.subplots(2, 3, figsize=(13, 7))
    t = np.array([a["t"] for a in T]); r = np.array([a["r"] for a in T]); eq = np.cumsum(r)
    a = ax[0][0]; a.plot(t, eq, lw=1); [a.axvline(v, color=c, ls="--", lw=0.8) for v, c in ((cut[0], "#888"), (cut[1], "#888"), (found, "#d62728")) if v]
    a.set_title("equity (R): train | val | holdout; red = found (forward after)", fontsize=8); a.tick_params(labelsize=6)
    ax[0][1].hist(r, bins=40, color="#1f77b4"); ax[0][1].set_title("R per trade (n=%d, mean %+.3f)" % (len(r), r.mean()), fontsize=8); ax[0][1].tick_params(labelsize=6)
    by = {}
    for a_ in T:
        by.setdefault(a_["sym"], []).append(a_["r"])
    m = sorted(((np.mean(v), k, len(v)) for k, v in by.items() if len(v) >= 3))
    pick = m[:6] + m[-6:]
    ax[0][2].barh([k for _, k, _ in pick], [v for v, _, _ in pick], color=["#d62728" if v < 0 else "#2ca02c" for v, _, _ in pick]); ax[0][2].set_title("mean R by instrument (worst/best, n>=3)", fontsize=8); ax[0][2].tick_params(labelsize=6)
    setup(ax[1][0], U, max(T, key=lambda z: z["r"]), "BEST"); setup(ax[1][1], U, min(T, key=lambda z: z["r"]), "WORST")
    seg = lambda lo, hi: [z["r"] for z in T if lo <= z["t"] < hi]
    txt = "%s\n%s\nfit %.3f  train %d/%+.3f  val %d/%+.3f  hold %d/%+.3f\nforward %d/%+.3f\nbreadth +ve instruments (train): %.0f%%" % (
        g["tpl"], json.dumps(g["p"]), x["fit"], x["train"]["n"], x["train"]["mean"], x["val"]["n"], x["val"]["mean"], x["hold"]["n"], x["hold"]["mean"],
        len(seg(found, 10 ** 18)), (np.mean(seg(found, 10 ** 18)) if seg(found, 10 ** 18) else 0), 100 * x["breadth"])
    ax[1][2].axis("off"); ax[1][2].text(0, 1, txt, va="top", fontsize=8, family="monospace", wrap=True)
    fig.tight_layout(); p = os.path.join(CH, "%02d_%s.png" % (rank, g["tpl"])); fig.savefig(p, dpi=70); plt.close(fig)
    return p


def main(n=6):
    st = se.load_pop(); U = se.load_universe("H1")
    if not st["top"] or not U:
        print("nothing to chart"); return 0
    os.makedirs(CH, exist_ok=True)
    for f in os.listdir(CH):
        os.remove(os.path.join(CH, f))
    picks = ([st["champion"]] if st.get("champion") else []) + st["top"]
    seen, out = set(), []
    for x in picks:
        if se.short(x["g"]) in seen:
            continue
        seen.add(se.short(x["g"]))
        p = one(U, x, len(out) + 1, st)
        if p:
            out.append(p)
        if len(out) >= n:
            break
    open(os.path.join(CH, "REVIEW_PROMPT.md"), "w").write(
        "Review these research-bot chart packs (paper strategies; no money at stake). For each chart answer: (1) does the equity curve rise in all four segments or only in train? "
        "(2) is the edge broad (many instruments positive) or driven by one or two? (3) is mean R per trade larger than the cost drag? (4) do the BEST and WORST setups look like the rule the "
        "template describes, or like data quirks (gaps, thin sessions)? (5) verdict: keep tracking, needs more data, or discard, with the single biggest reason. Be sceptical: hundreds of "
        "thousands of candidates were tried, so a good in-sample curve is expected by chance.\n")
    print("charts:", len(out)); return 0


if __name__ == "__main__":
    sys.exit(main())
