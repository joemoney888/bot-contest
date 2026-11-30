"""R scoring from account deals. Deals are the Open API's ProtoOADeal dicts. All money is scaled by moneyDigits.
Net P&L of a position = realised gross + swap on its closing deal(s) - commission on all its deals (sign-agnostic).
Label comes from the position's opening deal (server-generated closes carry none). 1R = GBP 500."""
from collections import defaultdict
import contest_config as k

MIN_TRADES = 20


def _money(raw, digits):
    return (raw or 0) / (10 ** (digits if digits is not None else 2))


def closed_trades(deals):
    """One record per position that has a closing deal: {label, llm, slot, net, r, closed_ms}."""
    label_of, comm, closes = {}, defaultdict(float), []
    for d in deals:
        pid, md = d.get("positionId"), d.get("moneyDigits")
        if d.get("label"):
            label_of.setdefault(pid, d["label"])
        comm[pid] += abs(_money(d.get("commission"), md))
        if d.get("closePositionDetail"):
            closes.append(d)
    by_pos = defaultdict(lambda: {"gross": 0.0, "swap": 0.0, "ms": 0})
    for d in closes:
        c = d["closePositionDetail"]; md = c.get("moneyDigits", d.get("moneyDigits"))
        r = by_pos[d["positionId"]]
        r["gross"] += _money(c.get("grossProfit"), md); r["swap"] += _money(c.get("swap"), md)
        r["ms"] = max(r["ms"], d.get("executionTimestamp", 0))
    out = []
    for pid, r in by_pos.items():
        label = label_of.get(pid)
        try:
            llm, slot, _ = k.parse_label(label)
        except ValueError:
            continue                                   # not one of the contest's bots
        net = r["gross"] + r["swap"] - comm[pid]
        out.append({"label": label, "llm": llm, "slot": slot, "net": net, "r": net / k.RISK_GBP, "closed_ms": r["ms"]})
    return sorted(out, key=lambda t: t["closed_ms"])


def total_r(trades, **match):
    return sum(t["r"] for t in trades if all(t[a] == v for a, v in match.items()))


def daily_stop_hit(trades, label, day_start_ms):
    """True if the label's realised R since day_start_ms is at or below -3R (no new entries that day)."""
    return sum(t["r"] for t in trades if t["label"] == label and t["closed_ms"] >= day_start_ms) <= k.DAILY_STOP_R


def kill_switch_hit(trades, llm):
    """True if the LLM's realised R across its three labels is at or below -15R. Realised only (known limitation)."""
    return total_r(trades, llm=llm) <= k.KILL_R


def standings(trades, slot_points=(5, 3, 1), empty=()):
    """Per-LLM total R, per-slot R and trade counts, slot points. `empty` = (llm, slot) pairs that did not compete."""
    table = {llm: {"total_r": 0.0, "slots": {}, "points": 0} for llm in k.LLMS}
    for llm in k.LLMS:
        for s in "ABC":
            ts = [t for t in trades if t["llm"] == llm and t["slot"] == s]
            table[llm]["slots"][s] = {"r": sum(t["r"] for t in ts), "trades": len(ts), "flag": len(ts) < MIN_TRADES}
            table[llm]["total_r"] += table[llm]["slots"][s]["r"]
    for s in "ABC":
        if not any(t["slot"] == s for t in trades):
            continue                                   # nobody traded this slot yet: no points
        field = sorted((l for l in k.LLMS if (l, s) not in set(empty)), key=lambda l: -table[l]["slots"][s]["r"])
        for pts, l in zip(slot_points, field):
            table[l]["points"] += pts
    return table


def format_table(table):
    lines = ["LLM      total R   points   A (R/trades)   B (R/trades)   C (R/trades)"]
    for llm, v in sorted(table.items(), key=lambda kv: -kv[1]["total_r"]):
        cells = "   ".join("%+.2f/%d%s" % (v["slots"][s]["r"], v["slots"][s]["trades"], "*" if v["slots"][s]["flag"] else " ") for s in "ABC")
        lines.append("%-8s %+7.2f   %5d    %s" % (llm, v["total_r"], v["points"], cells))
    lines.append("* fewer than %d trades (flagged)" % MIN_TRADES)
    return "\n".join(lines)
