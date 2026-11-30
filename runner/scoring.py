"""R scoring from account deals. Deals are the Open API's ProtoOADeal dicts. All money is scaled by moneyDigits.
Net P&L of a position = realised gross + swap on its closing deal(s) - commission on all its deals (sign-agnostic).
Label comes from the position's opening deal (server-generated closes carry none). 1R = GBP 500."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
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
    return sum(t["r"] for t in trades if k.same_bot(t["label"], label) and t["closed_ms"] >= day_start_ms) <= k.DAILY_STOP_R   # per bot across versions


def kill_switch_hit(trades, llm):
    """True if the LLM's realised R across its three labels is at or below -15R. Realised only (known limitation)."""
    return total_r(trades, llm=llm) <= k.KILL_R


def standings(trades, slot_points=(5, 3, 1), empty=(), idle=None):
    """Per-LLM total R, per-slot R and trade counts, slot points. `empty` = (llm, slot) pairs that did not compete."""
    table = {llm: {"total_r": 0.0, "slots": {}, "points": 0} for llm in k.LLMS}
    for llm in k.LLMS:
        for s in "ABC":
            ts = [t for t in trades if t["llm"] == llm and t["slot"] == s]
            table[llm]["slots"][s] = {"r": sum(t["r"] for t in ts), "trades": len(ts), "flag": len(ts) < MIN_TRADES}
            table[llm]["total_r"] += table[llm]["slots"][s]["r"]
    for llm in k.LLMS:                                 # idle-day deduction: counts toward total R for ranking, never toward the kill switch
        ded = sum(v["deduction_r"] for key, v in (idle or {}).items() if key.split("-")[0] == llm)
        table[llm]["deduction_r"] = ded
        table[llm]["net_total_r"] = table[llm]["total_r"] + ded
    for s in "ABC":
        if not any(t["slot"] == s for t in trades):
            continue                                   # nobody traded this slot yet: no points
        field = sorted((l for l in k.LLMS if (l, s) not in set(empty)), key=lambda l: -table[l]["slots"][s]["r"])
        for pts, l in zip(slot_points, field):
            table[l]["points"] += pts
    return table


def format_table(table):
    lines = ["LLM      net R   trading R   idle R   points   A (R/trades)   B (R/trades)   C (R/trades)"]
    for llm, v in sorted(table.items(), key=lambda kv: -kv[1]["net_total_r"]):
        cells = "   ".join("%+.2f/%d%s" % (v["slots"][s]["r"], v["slots"][s]["trades"], "*" if v["slots"][s]["flag"] else " ") for s in "ABC")
        lines.append("%-8s %+7.2f   %+7.2f   %+6.2f   %5d    %s" % (llm, v["net_total_r"], v["total_r"], v["deduction_r"], v["points"], cells))
    lines.append("* fewer than %d trades (flagged)" % MIN_TRADES)
    return "\n".join(lines)


# ---------------------------------------------------------------- idle-day deduction (Addendum 2, PM rulings 30 Nov 2026)
IDLE_R = 0.25
FAULT_CODES = {"RUNNER_FAULT", "NO_QUOTE"}                      # runner-side faults logged by scripts in logs/bot_events.csv
FULL_CLOSURES = {"index": {date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26)},
                 "fx": {date(2026, 12, 25), date(2027, 1, 1)}}
EARLY_CLOSES = {date(2026, 12, 24)}                              # PM: early-close days do not count as idle
KIND = {"A": "fx", "B": "fx", "C": "index"}


def _day(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).date()


def position_spans(deals, now_ms):
    """{label: [(open_day, close_day)]} in UTC days. A position still open runs to now."""
    label_of, opens, closes = {}, {}, {}
    for d in deals:
        pid = d.get("positionId")
        if d.get("label"):
            label_of.setdefault(pid, d["label"])
        ts = d.get("executionTimestamp", 0)
        if d.get("closePositionDetail"):
            closes[pid] = max(closes.get(pid, 0), ts)
        else:
            opens[pid] = min(opens.get(pid, ts), ts)
    out = defaultdict(list)
    for pid, o in opens.items():
        lab = label_of.get(pid)
        if lab:
            out[lab].append((_day(o), _day(closes.get(pid, now_ms))))
    return out


def idle_days(label, spans, start, through, fault_days=(), empty=()):
    """Mon-Fri UTC days from `start` to `through` inclusive on which the bot neither opened nor held a position.
    Exempt: empty slot, full market closures, early-close days, days with a logged runner-side fault. Days after the kill are NOT exempt."""
    llm, slot, _ = k.parse_label(label)
    if (llm, slot) in set(empty) or start is None:
        return []
    active = set()
    for o, c in spans.get(label, []):
        d = o
        while d <= c:
            active.add(d); d += timedelta(days=1)
    out, d = [], start
    while d <= through:
        if d.weekday() < 5 and d not in active and d not in FULL_CLOSURES[KIND[slot]] and d not in EARLY_CLOSES and d not in set(fault_days):
            out.append(d)
        d += timedelta(days=1)
    return out


def idle_report(deals, labels, starts, through, now_ms, faults=None, empty=()):
    """Per bot (LLM-slot, all versions together): idle days and deduction. `starts` = {label: first live run date}; `faults` = {label: set(days)}.
    Versions of the same bot share one idle count, so a new version cannot reset or double it."""
    spans = position_spans(deals, now_ms)
    groups = {}
    for lab in labels:
        llm, slot, _ = k.parse_label(lab)
        groups.setdefault((llm, slot), []).append(lab)
    rep = {}
    for (llm, slot), labs in groups.items():
        merged = {labs[0]: [sp for L in labels if k.same_bot(L, labs[0]) for sp in spans.get(L, [])]}
        # spans also include labels not listed (a promoted version before it has a start date)
        for L, v in spans.items():
            if k.same_bot(L, labs[0]) and L not in labels:
                merged[labs[0]] += v
        start = min((starts[L] for L in labs if starts.get(L)), default=None)
        fd = set().union(*[(faults or {}).get(L, set()) for L in labs])
        days = idle_days(labs[0], merged, start, through, fd, empty)
        rep["%s-%s" % (llm, slot)] = {"idle_days": days, "deduction_r": -IDLE_R * len(days)}
    return rep
