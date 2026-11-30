import io, json, pytest, alphavantage as av

def opener_for(payload):
    def op(url, timeout=0):
        assert "apikey=KEY" in url
        return io.BytesIO(json.dumps(payload).encode())
    return op

def test_parses_daily_oldest_first():
    d = {"Time Series (Daily)": {"2026-11-27": {"1. open": "2", "2. high": "3", "3. low": "1", "4. close": "2.5"},
                                 "2026-11-26": {"1. open": "1", "2. high": "2", "3. low": "0.5", "4. close": "1.5"}}}
    out = av.daily("SPY", key="KEY", opener=opener_for(d))
    assert [b["t"] for b in out] == ["2026-11-26", "2026-11-27"] and out[1]["c"] == 2.5

def test_rate_limit_notice_is_an_error_not_data():
    with pytest.raises(av.AVError):
        av.daily("SPY", key="KEY", opener=opener_for({"Information": "rate limit"}))

def test_missing_key(monkeypatch):
    monkeypatch.delenv("ALPHA_VANTAGE_API_KEY", raising=False)
    with pytest.raises(av.AVError):
        av.daily("SPY")
