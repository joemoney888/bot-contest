import csv, datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import postmortem as pm


def _deal(pid, side, vol, px, ts, close=None, label="GLM-A-v2"):
    d = {"positionId": pid, "tradeSide": side, "volume": vol, "filledVolume": vol, "executionPrice": px, "executionTimestamp": ts, "symbolId": 2, "label": label}
    if close:
        d["closePositionDetail"] = close
    return d


def test_parse_detail():
    d = pm.parse_detail("side=SELL lots=2.61 stop=0.00250 target=None branch=FALLBACK")
    assert d["side"] == "SELL" and d["branch"] == "FALLBACK" and d["target"] == "None"


def test_partial_close_fills_are_summed(tmp_path):
    t0 = int(dt.datetime(2026, 12, 1, 11, 0, tzinfo=dt.UTC).timestamp() * 1000)
    cp = lambda g, c: {"entryPrice": 1.3072, "grossProfit": g, "commission": c}
    deals = [_deal(1, 2, 100, 1.3072, t0), _deal(1, 1, 60, 1.3022, t0 + 3600000, cp(6000, -50)), _deal(1, 1, 40, 1.3022, t0 + 3600500, cp(4000, -30))]
    (tmp_path / "deals_GLM.json").write_text(json.dumps(deals))
    with open(tmp_path / "symbols.csv", "w") as f:
        f.write("account_tail,symbolId,name,digits,lotSize,minVolume,stepVolume,maxVolume\n...1,2,GBPUSD,5,1,1,1,1\n")
    with open(tmp_path / "bot_events.csv", "w") as f:
        f.write("ts_utc,label,code,detail\n")
    tr = pm.load_trades(str(tmp_path))
    assert len(tr) == 1 and abs(tr[0]["gross"] - 100.0) < 1e-9 and abs(tr[0]["commission"] + 0.8) < 1e-9 and tr[0]["side"] == "SELL"


def test_exit_reason():
    base = {"side": "SELL", "entry": 1.30, "exit": 1.3025, "stop_dist": 0.0025, "target_dist": 0.005, "time_exit": False}
    assert pm.exit_reason(dict(base)) == "stop"
    assert pm.exit_reason({**base, "exit": 1.295}) == "target"
    assert pm.exit_reason({**base, "time_exit": True}) == "time"
    assert pm.exit_reason({**base, "exit": 1.3005}) == "other"


def test_hindsight_uses_only_closed_bars_before_entry():
    import numpy as np
    hour = 3600 * 1000; n = 80; t = np.arange(n, dtype="int64") * hour
    c = np.linspace(100, 140, n); bars = {"t": t, "o": c.copy(), "h": c + 1, "l": c - 1, "c": c}
    tr = {"t_in": dt.datetime.fromtimestamp(t[50] / 1000 + 600, dt.UTC), "t_out": dt.datetime.fromtimestamp(t[55] / 1000, dt.UTC), "side": "BUY", "entry": c[50], "exit": c[55], "stop_dist": 1.0}
    h = pm.hindsight(tr, bars)
    assert h["aligned"] is True and h["mfe_r"] is not None
    bars2 = {k: v.copy() for k, v in bars.items()}; bars2["c"][50:] = 0.0                # future values must not change the context
    assert pm.hindsight(tr, bars2)["trend24_atr"] == h["trend24_atr"]
