"""SPX dealer-gamma forward logger (isolated from Ami's research loop; paper research only, no orders).
Each run appends ONE summary row per request to research/options_log/spx_snapshots.csv (total dealer gamma, levels, spot, model time) and, on the after-close run,
records any NEW dates of Tradytics' daily history to research/options_log/spx_history_firstseen.csv together with the time it was first seen, so that later
revisions of the 'historical' series can be detected. Summary numbers only: no strike rows, no chains, no raw responses, no key.
Rate limit of the account: 5 calls a minute, so the script waits between calls. Failures are logged as rows with the HTTP status so gaps are visible."""
import csv, hashlib, json, os, sys, time
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import options_probe as op

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "options_log")
SNAP, HIST = os.path.join(DIR, "spx_snapshots.csv"), os.path.join(DIR, "spx_history_firstseen.csv")
SNAP_COLS = ["logged_at_utc", "symbol", "dte_filter", "http", "model_time", "date", "spot", "spot_at", "total_gamma_usd_per_1pct", "call_wall", "put_wall", "flip", "max_pain", "model_sha8"]
HIST_COLS = ["first_seen_utc", "date", "close", "net_delta", "net_gamma_usd"]
PAUSE = 14


def scalar(v):
    if isinstance(v, (int, float, str)) or v is None:
        return v
    if isinstance(v, dict):
        for k in ("strike", "level", "price", "value"):
            if isinstance(v.get(k), (int, float)):
                return v[k]
    return json.dumps(v)[:60]


def get(path, params, fetch=op.fetch):
    st, ct, sz, body, err = fetch(op.TRADYTICS + path, params, send_key=True)
    if st == 429:
        time.sleep(35); st, ct, sz, body, err = fetch(op.TRADYTICS + path, params, send_key=True)
    d = None
    if st == 200:
        try:
            d = json.loads(body.decode("utf-8", "replace"))
        except Exception:
            d = None
    return st, d


def snapshot_row(now, dte, st, d):
    r = {"logged_at_utc": now, "symbol": "SPX", "dte_filter": "all" if dte is None else dte, "http": st}
    top = d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), dict) else {}
    lv = top.get("levels") if isinstance(top.get("levels"), dict) else {}
    r.update({"model_time": top.get("time"), "date": top.get("date"), "spot": top.get("spot"), "spot_at": top.get("spot_at"),
              "total_gamma_usd_per_1pct": top.get("total"), "call_wall": scalar(lv.get("call_wall")), "put_wall": scalar(lv.get("put_wall")),
              "flip": scalar(lv.get("flip")), "max_pain": scalar(lv.get("max_pain")),
              "model_sha8": hashlib.sha256(str(top.get("model", "")).encode()).hexdigest()[:8] if top.get("model") else None})
    return r


def append(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c) for c in cols})


def known_dates(path):
    if not os.path.exists(path):
        return set()
    with open(path) as f:
        return {r["date"] for r in csv.DictReader(f)}


def main(fetch=op.fetch, sleep=time.sleep, now=None):
    if not op.KEY:
        sys.exit("TRADYTICS_API_KEY not available: nothing logged.")
    now = now or datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ"); rows = []
    for dte in (None, 0):
        p = {"symbol": "SPX", "greek": "gamma", "limit": 1}
        if dte is not None:
            p["dte"] = dte
        st, d = get("/options/exposure", p, fetch)
        rows.append(snapshot_row(stamp, dte, st, d)); sleep(PAUSE)
    append(SNAP, SNAP_COLS, rows)
    op.say("snapshots logged: " + ", ".join("dte=%s http=%s total=%s" % (r["dte_filter"], r["http"], r["total_gamma_usd_per_1pct"]) for r in rows))
    if now.hour >= 20 or os.environ.get("LOG_HISTORY") == "1":
        frm = (now - timedelta(days=10)).strftime("%Y-%m-%d")
        st, d = get("/options/exposure/history", {"symbol": "SPX", "from": frm, "limit": 50}, fetch)
        recs = d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), list) else []
        seen = known_dates(HIST)
        new = [dict(r, first_seen_utc=stamp) for r in recs if isinstance(r, dict) and r.get("date") not in seen]
        append(HIST, HIST_COLS, new)
        op.say("history http=%s, new dates recorded: %d" % (st, len(new)))


if __name__ == "__main__":
    main()
