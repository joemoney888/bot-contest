"""Thin Alpha Vantage client for bots that want external data (optional; none of the current bots use it).
Key comes from the env var ALPHA_VANTAGE_API_KEY (repo secret). Never printed or logged. Returns plain lists of dicts, oldest first.
Rules for contest bots (see specs/ADDENDUM_2_IDLE_DAYS_AND_DATA.md): closed bars/values only, the data source must be named in the bot spec,
and a failed or rate-limited call means 'no signal' (never a guess). Check your plan's request limits before relying on it."""
import json, os, urllib.parse, urllib.request

BASE = "https://www.alphavantage.co/query"


class AVError(RuntimeError):
    pass


def _get(params, key=None, opener=urllib.request.urlopen, timeout=15):
    key = key or os.environ.get("ALPHA_VANTAGE_API_KEY")
    if not key:
        raise AVError("ALPHA_VANTAGE_API_KEY not set")
    url = BASE + "?" + urllib.parse.urlencode(dict(params, apikey=key))
    with opener(url, timeout=timeout) as r:
        data = json.loads(r.read().decode())
    for bad in ("Error Message", "Note", "Information"):          # error / rate-limit notices come back as 200 with one of these keys
        if bad in data:
            raise AVError(str(data[bad])[:120])
    return data


def _series(data, key_prefix):
    k = next((x for x in data if x.startswith(key_prefix)), None)
    if k is None:
        raise AVError("unexpected response shape")
    return [{"t": t, "o": float(v["1. open"]), "h": float(v["2. high"]), "l": float(v["3. low"]), "c": float(v["4. close"])}
            for t, v in sorted(data[k].items())]


def daily(symbol, key=None, opener=urllib.request.urlopen):
    return _series(_get({"function": "TIME_SERIES_DAILY", "symbol": symbol, "outputsize": "compact"}, key, opener), "Time Series")


def fx_daily(frm, to, key=None, opener=urllib.request.urlopen):
    return _series(_get({"function": "FX_DAILY", "from_symbol": frm, "to_symbol": to, "outputsize": "compact"}, key, opener), "Time Series")


def intraday(symbol, interval="15min", key=None, opener=urllib.request.urlopen):
    return _series(_get({"function": "TIME_SERIES_INTRADAY", "symbol": symbol, "interval": interval, "outputsize": "compact"}, key, opener), "Time Series")
