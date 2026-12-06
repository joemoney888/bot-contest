"""SPX dealer-gamma daily association study, implementing research/options/GEX_DAILY_STUDY_REGISTRATION.md exactly. Run ONCE. Research only.
Fetches Tradytics SPX exposure history (key from the environment), analyses it in memory, writes only summary results to research/out/options_gex_study.json and .md."""
import json, os, sys, time
from datetime import date
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import options_probe as op

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "out", "options_gex_study.json")
NULL_RUNS, LAGS = 1000, 5


def build(rows):
    """rows: dicts with date, close, net_gamma_usd (date order). Returns arrays (G, v, y, dates) for days t with 20 trailing returns and a next-day return."""
    rows = sorted(rows, key=lambda r: r["date"])
    d = [date.fromisoformat(r["date"]) for r in rows]; c = np.array([float(r["close"]) for r in rows]); g = np.array([float(r["net_gamma_usd"]) for r in rows])
    ret = np.full(len(rows), np.nan)
    for i in range(1, len(rows)):
        if (d[i] - d[i - 1]).days <= 5 and c[i] > 0 and c[i - 1] > 0:
            ret[i] = 100 * np.log(c[i] / c[i - 1])
    G, V, Y, D = [], [], [], []
    for t in range(20, len(rows) - 1):
        w = ret[t - 19:t + 1]
        if np.isnan(w).any() or np.isnan(ret[t + 1]):
            continue
        G.append(g[t]); V.append(np.abs(w).mean()); Y.append(abs(ret[t + 1])); D.append(d[t].isoformat())
    return np.array(G), np.array(V), np.array(Y), D


def ols_nw(y, X, lags=LAGS):
    n, k = X.shape; XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    S = (X * e[:, None]).T @ (X * e[:, None])
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1); Gm = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None]); S += w * (Gm + Gm.T)
    cov = XtX_inv @ S @ XtX_inv
    return b, np.sqrt(np.diag(cov)), 1 - (e @ e) / (((y - y.mean()) ** 2).sum())


def fit(neg, v, y):
    X = np.column_stack([np.ones(len(y)), v, neg.astype(float)])
    b, se, r2 = ols_nw(y, X)
    return float(b[2]), float(b[2] / se[2]) if se[2] > 0 else 0.0, float(b[1]), float(r2)


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)).astype(float), np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def analyse(G, V, Y, D, seed=20261206):
    neg = (G < 0).astype(int); n = len(Y)
    out = {"n_days": n, "first_day": D[0] if n else None, "last_day": D[-1] if n else None}
    if n < 60 or neg.sum() < 10 or neg.sum() > n - 10:
        out.update({"PASS": False, "note": "too few days or too few of one sign for the model"}); return out
    c, t, b, r2 = fit(neg, V, Y)
    half = n // 2; c1 = fit(neg[:half], V[:half], Y[:half])[0]; c2 = fit(neg[half:], V[half:], Y[half:])[0]
    rng = np.random.default_rng(seed); nulls = []
    for _ in range(NULL_RUNS):
        k = int(rng.integers(10, n - 9)); nulls.append(fit(np.roll(neg, k), V, Y)[0])
    p975 = float(np.percentile(nulls, 97.5))
    rules = {"a_t_ge_2.0": bool(t >= 2.0), "b_c_ge_10pct_of_mean_y": bool(c >= 0.10 * Y.mean()), "c_positive_in_both_halves": bool(c1 > 0 and c2 > 0), "d_above_null_p975": bool(c > p975)}
    q = np.digitize(G, np.percentile(G, [25, 50, 75]))
    out.update({"share_negative": float(neg.mean()), "mean_y_neg": float(Y[neg == 1].mean()), "mean_y_pos": float(Y[neg == 0].mean()), "mean_y": float(Y.mean()),
                "c": c, "nw_t": float(t), "b_prior_vol": b, "r2": r2, "c_first_half": float(c1), "c_second_half": float(c2), "null_p975": p975, "null_mean": float(np.mean(nulls)),
                "spearman_G_vs_y": spearman(G, Y), "mean_y_by_G_quartile": [float(Y[q == i].mean()) for i in range(4)], "rules": rules, "PASS": bool(all(rules.values()))})
    return out


def fetch_history():
    rows, cur = [], None
    for _ in range(5):
        p = {"symbol": "SPX", "limit": 1000}
        if cur:
            p["cursor"] = cur
        st, ct, sz, body, err = op.fetch(op.TRADYTICS + "/options/exposure/history", p, send_key=True)
        if st == 429:
            time.sleep(35); continue
        if st != 200:
            sys.exit("history request failed with HTTP %s" % st)
        d = json.loads(body.decode("utf-8", "replace")); rows += d.get("data", [])
        cur = d.get("next_cursor")
        if not cur:
            break
        time.sleep(14)
    return rows


def main():
    if os.path.exists(OUT_JSON):
        sys.exit("options_gex_study.json exists: this study is run ONCE. Refusing.")
    if not op.KEY:
        sys.exit("TRADYTICS_API_KEY not available.")
    rows = fetch_history(); G, V, Y, D = build(rows); res = analyse(G, V, Y, D)
    res.update({"spec": "research/options/GEX_DAILY_STUDY_REGISTRATION.md", "N_ledger": 941570, "raw_rows_fetched": len(rows),
                "caveat": "retrospective; the daily history is not verified point-in-time (look-ahead not excluded); association, not a trading rule"})
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True); json.dump(res, open(OUT_JSON, "w"), indent=1)
    L = ["# SPX dealer gamma vs next-day absolute move (run once)", "", "Spec: research/options/GEX_DAILY_STUDY_REGISTRATION.md. %s days, %s to %s." % (res["n_days"], res["first_day"], res["last_day"]), "",
         "**%s**" % ("PASSED the frozen rule (retrospective, look-ahead not excluded; association, not an edge)" if res["PASS"] else "CLOSED: did not meet the frozen rule"), ""]
    if "c" in res:
        L += ["| item | value |", "|---|---|", "| share of negative-gamma days | %.0f%% |" % (100 * res["share_negative"]), "| mean next-day abs move, neg / pos gamma | %.3f / %.3f %% |" % (res["mean_y_neg"], res["mean_y_pos"]),
              "| extra move on negative-gamma days (c), after prior volatility | %+.3f pp (NW t %.2f) |" % (res["c"], res["nw_t"]), "| c in first / second half | %+.3f / %+.3f |" % (res["c_first_half"], res["c_second_half"]),
              "| null 97.5th percentile of c | %+.3f |" % res["null_p975"], "| prior-volatility coefficient, R-squared | %.3f, %.3f |" % (res["b_prior_vol"], res["r2"]),
              "| Spearman(G, next-day abs move) | %+.3f |" % res["spearman_G_vs_y"], "| mean abs move by gamma quartile (low to high) | %s |" % ", ".join("%.3f" % x for x in res["mean_y_by_G_quartile"]), "",
              "Rules: " + ", ".join("%s=%s" % kv for kv in res["rules"].items())]
    else:
        L.append(res.get("note", ""))
    L += ["", "Caveat: " + res["caveat"]]
    open(os.path.join(HERE, "out", "options_gex_study.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
