"""Options-data probe (read-only, manual). Makes a handful of small requests to Tradytics and one to OnclickMedia and prints only the SHAPE of each answer
(status, size, field names, counts, first/last date, which key fields exist). It never prints the API key, a full URL, a query string or a response body.
It writes nothing to the repository. Not connected to Ami's research loop."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error

TRADYTICS = "https://tradytics.com/api/public/v1"
KEY = os.environ.get("TRADYTICS_API_KEY", "")
MAX_BYTES = 1_500_000
OUT = []


def say(s=""):
    s = str(s)
    if KEY:
        s = s.replace(KEY, "***")
    print(s); OUT.append(s)


def fetch(url, params=None, send_key=False):
    """Returns (status, content_type, size, body_bytes, error_name). The URL is never printed; only the exception TYPE is reported."""
    q = dict(params or {})
    if send_key:
        q["apiKey"] = KEY
    full = url + ("?" + urllib.parse.urlencode(q) if q else "")
    try:
        req = urllib.request.Request(full, headers={"User-Agent": "ami-options-probe/1", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read(MAX_BYTES + 1)
            return r.status, r.headers.get("Content-Type", ""), len(body), body[:MAX_BYTES], None
    except urllib.error.HTTPError as e:
        try:
            body = e.read(2000)
        except Exception:
            body = b""
        return e.code, e.headers.get("Content-Type", "") if e.headers else "", len(body), body, "HTTPError"
    except Exception as e:
        return None, "", 0, b"", type(e).__name__


def field_names(obj, depth=0, acc=None):
    acc = set() if acc is None else acc
    if depth > 4:
        return acc
    if isinstance(obj, dict):
        for k, v in obj.items():
            acc.add(str(k)); field_names(v, depth + 1, acc)
    elif isinstance(obj, list):
        for v in obj[:5]:
            field_names(v, depth + 1, acc)
    return acc


def has(names, *subs):
    low = [n.lower() for n in names]
    return any(any(s in n for s in subs) for n in low)


def records_of(d):
    """The list of records in a response: data (list), or data.rows, or a bare list; else None."""
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        x = d.get("data", d)
        if isinstance(x, list):
            return x
        if isinstance(x, dict):
            for k in ("rows", "items", "results", "contracts", "chain", "options"):
                if isinstance(x.get(k), list):
                    return x[k]
    return None


def date_span(rows):
    for k in ("date", "session", "day", "time", "timestamp", "t"):
        vals = [r.get(k) for r in rows if isinstance(r, dict) and r.get(k) is not None]
        if vals:
            return k, str(vals[0])[:25], str(vals[-1])[:25]
    return None, None, None


def summarise(label, provider, endpoint, status, ctype, size, body, err, exposure=False, history=False):
    say("### " + label)
    say("- provider: %s | endpoint: %s" % (provider, endpoint))
    say("- HTTP status: %s%s | content-type: %s | bytes: %s" % (status, " (request error: %s)" % err if err and status is None else "", ctype.split(";")[0] or "-", size))
    if status != 200:
        txt = body[:160].decode("utf-8", "replace").replace("\n", " ") if body else ""
        say("- NOT SUCCESSFUL. Short message: %s" % (txt if txt and not txt.lstrip().startswith("<") else "(empty or HTML)"))
        say(); return None
    if body.lstrip()[:1] == b"<":
        say("- RESPONSE IS HTML, not JSON (login page or error page)"); say(); return None
    try:
        d = json.loads(body.decode("utf-8", "replace"))
    except Exception:
        say("- JSON valid: NO"); say(); return None
    say("- JSON valid: yes | top-level type: %s" % type(d).__name__)
    if isinstance(d, dict):
        say("- top-level keys: %s" % sorted(d.keys())[:25])
    rows = records_of(d)
    inner = d.get("data") if isinstance(d, dict) else None
    say("- data is: %s | records returned: %s" % (type(inner).__name__ if inner is not None else "absent", len(rows) if rows is not None else "n/a"))
    names = field_names(rows[:5] if rows else d)
    say("- field names (first records, max 40): %s" % sorted(names)[:40])
    say("- has gamma: %s | open interest: %s | IV: %s | delta: %s | bid/ask: %s | call/put/net: %s" % (
        has(names, "gamma"), has(names, "open_interest", "openinterest", "oi"), has(names, "iv", "implied"), has(names, "delta"), has(names, "bid") and has(names, "ask"), has(names, "call") and has(names, "put") and has(names, "net")))
    tsf = sorted(n for n in names if any(s in n.lower() for s in ("time", "date", "_at", "timestamp")))
    say("- timestamp-like fields: %s" % tsf[:12])
    if rows:
        k, first, last = date_span(rows)
        if k:
            say("- first / last value of '%s': %s / %s" % (k, first, last))
    cur = isinstance(d, dict) and (d.get("next_cursor") is not None or (isinstance(inner, dict) and inner.get("next_cursor") is not None))
    say("- cursor-paged with more pages waiting: %s" % cur)
    if exposure:
        top = inner if isinstance(inner, dict) else (d if isinstance(d, dict) else {})
        for k in ("symbol", "time", "date", "spot", "spot_at", "greek", "unit", "model", "total"):
            v = top.get(k, "<absent>")
            say("  %-8s %s" % (k, json.dumps(v)[:(700 if k == "model" else 80)] if not isinstance(v, (dict, list)) else type(v).__name__))
        lv = top.get("levels")
        say("  levels   %s" % (sorted(lv.keys())[:12] if isinstance(lv, dict) else ("<absent>" if lv is None else type(lv).__name__)))
        rr = top.get("rows")
        say("  rows     %s returned; row fields: %s" % (len(rr) if isinstance(rr, list) else "<absent>", sorted(field_names(rr[:3]))[:20] if rr else "-"))
    if history and rows:
        say("- observations: %d | first %s | last %s | more pages: %s" % (len(rows), date_span(rows)[1], date_span(rows)[2], cur))
    say()
    return d


def tradytics(label, path, params, **kw):
    st, ct, sz, body, err = fetch(TRADYTICS + path, params, send_key=True)
    if st == 429:                                                   # account limit is 5 calls a minute: wait once and retry
        time.sleep(35)
        st, ct, sz, body, err = fetch(TRADYTICS + path, params, send_key=True)
    return summarise(label, "Tradytics", path + "  params=" + json.dumps(params), st, ct, sz, body, err, **kw), st


def main():
    say("# Options probe (read-only). Shapes only; no key, no URLs, no bodies.")
    say("Run time (UTC): " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())); say()
    if not KEY:
        say("TRADYTICS_API_KEY is not available to this workflow. Tradytics tests skipped (check the secret name and that it is a repository secret).")
    else:
        t = []
        t.append(("T1 SPX exposure history", "/options/exposure/history", {"symbol": "SPX", "limit": 1000}, dict(history=True)))
        t.append(("T2 NDX exposure history", "/options/exposure/history", {"symbol": "NDX", "limit": 1000}, dict(history=True)))
        t.append(("T3 SPX dealer gamma by strike, 0DTE", "/options/exposure", {"symbol": "SPX", "greek": "gamma", "by": "strike", "dte": 0, "limit": 5}, dict(exposure=True)))
        t.append(("T4 NDX dealer gamma by strike, 0DTE", "/options/exposure", {"symbol": "NDX", "greek": "gamma", "by": "strike", "dte": 0, "limit": 5}, dict(exposure=True)))
        t.append(("T5 SPX model snapshot at 2026-11-13T19:30:30Z", "/options/exposure", {"symbol": "SPX", "greek": "gamma", "at": "2026-11-13T19:30:30Z", "limit": 5}, dict(exposure=True)))
        t.append(("T6 SPY chain on 2026-11-13", "/options/chain", {"symbol": "SPY", "date": "2026-11-13", "max_dte": 7, "min_otm_pct": -1, "max_otm_pct": 1, "limit": 5}, {}))
        t.append(("T7 SPY open interest on 2026-11-13", "/options/open-interest", {"symbol": "SPY", "date": "2026-11-13", "by": "expiry", "limit": 10}, {}))
        if os.environ.get("PROBE_SET") == "retry":                   # only the requests that were rate-limited or truncated last time
            t = [x for x in t if x[0].startswith(("T3", "T5", "T6", "T7"))]
        calls = 0
        for label, path, params, kw in t:
            d, st = tradytics(label, path, params, **kw); calls += 1; time.sleep(14)
            empty = d is None or not (records_of(d) or (isinstance(d.get("data"), dict) and d["data"].get("rows")))
            if label.startswith(("T3", "T4")) and empty:                 # one extra diagnostic only if the 0DTE request returned nothing
                p2 = dict(params); p2["dte"] = 7
                tradytics(label + " (fallback dte=7)", path, p2, **kw); calls += 1; time.sleep(14)
        say("Tradytics requests made: %d" % calls); say()
    st, ct, sz, body, err = fetch("https://api.onclickmedia.com/options/", {"ticker": "TSLA", "date": "2025-01-13", "expiration": "2025-01-17", "type": "call", "strike": 300, "data": "all", "output": "json-v1"})
    summarise("O1 OnclickMedia historical TSLA call sample (2025-01-13)", "OnclickMedia", "/options/ (documented sample)", st, ct, sz, body, err)
    if os.environ.get("PROBE_SET") == "retry":                       # one recent-date request, to learn what date range the free access allows
        st, ct, sz, body, err = fetch("https://api.onclickmedia.com/options/", {"ticker": "SPY", "date": "2026-12-01", "expiration": "2026-12-04", "type": "call", "strike": 730, "data": "all", "output": "json-v1"})
        summarise("O2 OnclickMedia recent SPY call sample (2026-12-01)", "OnclickMedia", "/options/ (recent date)", st, ct, sz, body, err)
    say("Not tested here: ZIP/bulk downloads, other OnclickMedia endpoints, any independent GEX calculation.")
    sp = os.environ.get("GITHUB_STEP_SUMMARY")
    if sp:
        with open(sp, "a") as f:
            f.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
