"""Loads the dated Upcomers rule profile. Rules are versioned files; never edit an old version, add a new dated one."""
import json, os, glob

D = os.path.join(os.path.dirname(__file__), "rules")


def load(version=None):
    files = sorted(glob.glob(os.path.join(D, "*.json")))
    p = os.path.join(D, version + ".json") if version else files[-1]
    return json.load(open(p))


def safe_risk_pct(profile, buffer=0.5):
    """Largest per-trade risk (percent of initial balance) that keeps the single-trade cap at `buffer` x its limit."""
    return profile["single_trade_loss_pct"] * buffer
