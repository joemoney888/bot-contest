import os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import search as se, templates as tp


def test_mutate_stays_in_bounds_and_template():
    random.seed(1)
    for _ in range(200):
        g = se.random_genome(); m = se.mutate(g)
        assert m["tpl"] == g["tpl"]
        for k, (lo, hi, kind) in tp.space(m["tpl"]).items():
            assert lo <= m["p"][k] <= hi


def test_crossover_and_key_stable():
    random.seed(2)
    a = {"tpl": "donchian", "p": {"n": 20, "k_atr": 1.0, "tgt": 1.0, "hold": 10, "fade": 0}}
    b = {"tpl": "donchian", "p": {"n": 50, "k_atr": 2.0, "tgt": 2.0, "hold": 20, "fade": 1}}
    c = se.crossover(a, b)
    assert all(c["p"][k] in (a["p"][k], b["p"][k]) for k in a["p"])
    assert se.short(a) == se.short(dict(a, tf="H1"))               # tf tag must not change identity


def test_niche_merges_stop_target_clones_and_veto():
    a = {"tpl": "momentum", "p": {"n": 17, "thr": 5.967, "k_atr": 3.6, "tgt": 4.0, "hold": 21, "fade": 1}}
    b = {"tpl": "momentum", "p": {"n": 17, "thr": 5.967, "k_atr": 3.1, "tgt": 3.7, "hold": 20, "fade": 1}}
    assert se.niche(a) == se.niche(b)
    assert se.vetoed({"hold": {"n": 100, "mean": -0.2}}) and not se.vetoed({"hold": {"n": 10, "mean": -0.2}}) and not se.vetoed({"hold": {"n": 100, "mean": 0.1}})


def test_cap_per_template_keeps_variety():
    ranked = [{"g": {"tpl": "rsi_rev"}, "fit": 1 - i * 0.01} for i in range(6)] + [{"g": {"tpl": "orb"}, "fit": 0.1}, {"g": {"tpl": "donchian"}, "fit": 0.05}]
    out = se.cap_per_template(ranked)
    assert [x["g"]["tpl"] for x in out].count("rsi_rev") == 3 and {"orb", "donchian"} <= {x["g"]["tpl"] for x in out}
    assert [x["fit"] for x in out] == sorted([x["fit"] for x in out], reverse=True)
