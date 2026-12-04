"""Per-instrument cost table: what one round trip costs in R at a typical stop (2 x ATR(14,H1)), using the same spread x 1.5 buffer as the simulator.
An instrument whose typical cost is above search.COST_CAP (0.20 R) cannot pay for itself, so the simulator skips such trades.
Usage: python cost_table.py  -> out/cost_table.md"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as se, backtest as bt


def table(U, k=2.0):
    rows = []
    for name, d in U.items():
        a = d["atr"][np.isfinite(d["atr"]) & (d["atr"] > 0)]
        if len(a) < 50:
            continue
        stop = k * float(np.median(a))
        rows.append((name, 1.5 * d["spread"] / stop, d["spread"] / float(np.median(a))))
    return sorted(rows, key=lambda r: r[1])


if __name__ == "__main__":
    rows = table(se.load_universe("H1"))
    ok = [r for r in rows if r[1] <= se.COST_CAP]
    L = ["# Cost table (round-trip cost in R at stop = 2 x ATR(14,H1), spread x %.1f)" % bt.SPREAD_BUFFER, "",
         "Cap %.2f R: %d of %d instruments pass. Trades above the cap are skipped by the simulator." % (se.COST_CAP, len(ok), len(rows)), "",
         "| instrument | cost R | spread/ATR | tradable |", "|---|---|---|---|"]
    L += ["| %s | %.3f | %.3f | %s |" % (n, c, r, "yes" if c <= se.COST_CAP else "no") for n, c, r in rows]
    os.makedirs(se.OUT, exist_ok=True)
    open(os.path.join(se.OUT, "cost_table.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:4]))
