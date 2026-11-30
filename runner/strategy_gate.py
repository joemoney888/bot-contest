"""Automatic gate for self-written strategy files (no human or LLM review). A strategy file may change WHAT a bot trades on; it can never touch
the runner's risk controls (sizing, attached stop, one position, 3R daily stop, -15R kill, demo-only, account/label checks), because those live in the runner.
The gate checks that the file is safe to import and honours the call contract. It says nothing about whether the strategy is any good.
File name: <slot>_v<N>.py (N >= 2) in bots/<llm>/proposals/. Contract: META dict, decide(bars, now, entries_today, d1), finalize(sig, fill)."""
import ast, json, math, os, re, subprocess, sys
import contest_config as k

ALLOWED_IMPORTS = {"datetime", "math", "statistics", "collections", "typing", "decimal", "indicators", "us_calendar", "zoneinfo", "itertools", "functools"}
BANNED_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "getattr", "setattr", "delattr", "input", "breakpoint", "vars", "memoryview", "exit", "quit"}
HARD_LOT_CAP = {"A": 6, "B": 3, "C": 25}
PERIODS = {"M5", "M15", "H1"}
TZS = {"Europe/London", "America/New_York", "UTC"}
FILE_RE = re.compile(r"^([abc])_v(\d+)\.py$")
HERE = os.path.dirname(os.path.abspath(__file__))


def static_check(src):
    """Returns a list of problems (empty = ok)."""
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return ["syntax error: %s" % e]
    bad = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in ALLOWED_IMPORTS:
                    bad.append("import not allowed: %s" % a.name)
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] not in ALLOWED_IMPORTS or n.level:
                bad.append("import not allowed: %s" % n.module)
        elif isinstance(n, ast.Name) and n.id in BANNED_NAMES:
            bad.append("name not allowed: %s" % n.id)
        elif isinstance(n, ast.Attribute) and n.attr.startswith("__"):
            bad.append("dunder attribute not allowed: %s" % n.attr)
        elif isinstance(n, (ast.Global, ast.Nonlocal, ast.AsyncFunctionDef, ast.Await)):
            bad.append("construct not allowed: %s" % type(n).__name__)
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for need in ("decide", "finalize"):
        if need not in names:
            bad.append("missing function %s" % need)
    has_meta = any(isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "META" for t in n.targets) for n in tree.body)
    if not has_meta:
        bad.append("missing META")
    return bad


def check_meta(meta, slot):
    bad = []
    if meta.get("symbol") != k.SLOT_SYMBOL[slot.upper()]:
        bad.append("symbol must be %s" % k.SLOT_SYMBOL[slot.upper()])
    if meta.get("period") not in PERIODS: bad.append("period must be one of %s" % sorted(PERIODS))
    if not (isinstance(meta.get("lookback_days"), int) and 1 <= meta["lookback_days"] <= 30): bad.append("lookback_days 1..30")
    if meta.get("d1_days", 0) not in range(0, 401): bad.append("d1_days 0..400")
    if meta.get("max_per_day") not in (1, 2, 3): bad.append("max_per_day 1..3")
    for f in ("day_tz", "exit_tz"):
        if meta.get(f) not in TZS: bad.append("%s must be one of %s" % (f, sorted(TZS)))
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", str(meta.get("exit_time", ""))): bad.append("exit_time HH:MM")
    mh = meta.get("max_hold_minutes")
    if mh is not None and not (isinstance(mh, int) and 5 <= mh <= 3 * 24 * 60): bad.append("max_hold_minutes None or 5..4320")
    sc = meta.get("spread_cap")
    if sc is not None and not (isinstance(sc, (int, float)) and sc > 0): bad.append("spread_cap None or > 0")
    if meta.get("drift_guard", True) not in (True, False): bad.append("drift_guard bool")
    ml = meta.get("max_lots", HARD_LOT_CAP[slot.upper()])
    if not (isinstance(ml, (int, float)) and 0 < ml <= HARD_LOT_CAP[slot.upper()]): bad.append("max_lots must be <= %s" % HARD_LOT_CAP[slot.upper()])
    for f in ("entry_wait", "exit_wait"):                                  # STREAM-style bounded spread waits (see GLM-C): enter/exit at once if spread <= cap, else re-check; never skip
        w = meta.get(f)
        if w is not None and not (isinstance(w, dict) and set(w) == {"cap", "interval", "max"} and w["cap"] > 0 and 1 <= w["interval"] <= 30 and 0 < w["max"] <= 240):
            bad.append("%s must be None or {cap>0, interval 1..30, max 1..240}" % f)
    allowed = {"entry_wait", "exit_wait", "symbol", "period", "lookback_days", "d1_days", "max_per_day", "day_tz", "exit_tz", "exit_time", "exit_next_trading_day",
               "max_hold_minutes", "spread_cap", "drift_guard", "max_lots", "notes"}
    extra = set(meta) - allowed
    if extra: bad.append("unknown META keys: %s" % sorted(extra))
    return bad


def validate_file(path, timeout=60):
    """Full gate. Returns (ok, [problems])."""
    name = os.path.basename(path)
    m = FILE_RE.match(name)
    if not m:
        return False, ["file name must look like a_v2.py (slot a/b/c, version >= 2)"]
    if int(m.group(2)) < 2:
        return False, ["version must be >= 2 (v1 is the original bot)"]
    src = open(path).read()
    if len(src) > 100_000:
        return False, ["file too large"]
    probs = static_check(src)
    if probs:
        return False, probs
    try:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "strategy_probe.py"), path, m.group(1).upper()],
                           capture_output=True, text=True, timeout=timeout, cwd=HERE)
    except subprocess.TimeoutExpired:
        return False, ["probe timed out (too slow or infinite loop)"]
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return False, ["probe crashed: %s" % (r.stderr or r.stdout)[-300:]]
    return (not out["problems"]), out["problems"]
