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
