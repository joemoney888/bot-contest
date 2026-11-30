"""Runs a candidate strategy file on synthetic data in a throwaway process. Prints one JSON line {"problems": [...]}.
Usage: python -I strategy_probe.py <file> <slot letter>"""
import copy, importlib.util, json, math, os, random, sys
from datetime import datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "bots"))
import strategy_gate as g

PRICE = {"A": 1.26, "B": 3600.0, "C": 26000.0}


def bars(slot, period, now, n, rng):
    step = {"M5": 5, "M15": 15, "H1": 60, "D1": 1440}[period]
    p, out = PRICE[slot], []
    t0 = now - timedelta(minutes=step * n)
    for i in range(n):
        o = p; c = p * (1 + rng.gauss(0, 0.0004 if step < 1440 else 0.004)); h = max(o, c) * (1 + abs(rng.gauss(0, 0.0002))); l = min(o, c) * (1 - abs(rng.gauss(0, 0.0002)))
        out.append({"t": t0 + timedelta(minutes=step * i), "o": o, "h": h, "l": l, "c": c}); p = c
    return out


def main(path, slot):
    probs = []
    src = open(path).read()
    spec = importlib.util.spec_from_file_location("candidate", path)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        print(json.dumps({"problems": ["import failed: %s: %s" % (type(e).__name__, e)]})); return
    meta = getattr(mod, "META", None)
    if not isinstance(meta, dict):
        print(json.dumps({"problems": ["META must be a dict"]})); return
    probs += g.check_meta(meta, slot)
    if not callable(getattr(mod, "decide", None)) or not callable(getattr(mod, "finalize", None)):
        probs.append("decide/finalize not callable")
    if probs:
        print(json.dumps({"problems": probs})); return
    rng = random.Random(7)
    signals = 0
    price = PRICE[slot]
    for i in range(240):
        now = datetime(2026, 12, 1, tzinfo=timezone.utc) + timedelta(minutes=rng.randrange(0, 60 * 24 * 40))
        b = bars(slot, meta["period"], now, rng.choice([5, 60, 250, 600]), rng)
        d1 = bars(slot, "D1", now, rng.choice([0, 10, 70, 150]), rng) if meta.get("d1_days") else None
        b0, d0 = copy.deepcopy(b), copy.deepcopy(d1)
        try:
            sig = mod.decide(b, now, rng.choice([0, 1, 2]), d1)
        except Exception as e:
            probs.append("decide raised %s: %s" % (type(e).__name__, str(e)[:100])); break
        if b != b0 or d1 != d0:
            probs.append("decide modified its input"); break
        if sig is None:
            continue
        signals += 1
        if not isinstance(sig, dict) or sig.get("side") not in ("BUY", "SELL") or not isinstance(sig.get("trigger_close"), (int, float)) or not math.isfinite(sig["trigger_close"]):
            probs.append("signal must be a dict with side BUY/SELL and a finite trigger_close"); break
        try:
            fin = mod.finalize(sig, sig["trigger_close"])
        except Exception as e:
            probs.append("finalize raised %s: %s" % (type(e).__name__, str(e)[:100])); break
        if fin is None:
            continue
        sd, td = fin.get("stop_distance"), fin.get("target_distance")
        if not (isinstance(sd, (int, float)) and math.isfinite(sd) and 0.0001 * price <= sd <= 0.05 * price):
            probs.append("stop_distance must be finite, between 0.01%% and 5%% of price (got %r)" % (sd,)); break
        if td is not None and not (isinstance(td, (int, float)) and math.isfinite(td) and 0 < td <= 20 * sd):
            probs.append("target_distance must be None or > 0 and <= 20 x stop"); break
    print(json.dumps({"problems": probs, "signals": signals}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
