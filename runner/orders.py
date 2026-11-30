"""Build and (only when explicitly enabled) send orders. Default is a dry run: nothing is sent."""
import os
import contest_config as k
from safety import check_order, SafetyError


def price_guard(live_price, trigger_close, stop_distance, frac=0.25):
    """True if the live price is within frac x stop_distance of the trigger bar's close."""
    return abs(live_price - trigger_close) <= frac * stop_distance


def build_market_order(account_id, symbol_id, side, volume, stop_distance, target_distance, label, client_order_id):
    from sizing import relative
    if side not in ("BUY", "SELL"):
        raise ValueError("side must be BUY or SELL")
    if volume <= 0 or stop_distance <= 0:
        raise ValueError("volume and stop distance must be positive")
    p = {"ctidTraderAccountId": account_id, "symbolId": symbol_id, "orderType": k.ORDER_MARKET,
         "tradeSide": k.SIDE_BUY if side == "BUY" else k.SIDE_SELL, "volume": int(volume),
         "relativeStopLoss": relative(stop_distance), "label": label, "clientOrderId": str(client_order_id)[:50]}
    if target_distance:
        p["relativeTakeProfit"] = relative(target_distance)
    return {"payloadType": k.NEW_ORDER_REQ, "payload": p}


def build_close(account_id, position_id, volume):
    return {"payloadType": k.CLOSE_POSITION_REQ, "payload": {"ctidTraderAccountId": account_id, "positionId": position_id, "volume": int(volume)}}


def live_enabled():
    return os.environ.get("CONTEST_LIVE") == "1"


async def send(link, request, llm, symbol_name, account_llm, live=None):
    """Refuses unless the label matches the account and slot. Sends only if CONTEST_LIVE=1, else returns a dry-run record."""
    p = request["payload"]
    if "label" in p:                                   # entry orders carry a label; closes act on a position by id
        check_order(p["label"], llm, symbol_name, account_llm)
    elif llm != account_llm:
        raise SafetyError("LLM does not match account")
    if not (live_enabled() if live is None else (live and live_enabled())):
        return {"dry_run": True, "request": request}
    return await link.call(request["payloadType"], p, k.EXECUTION_EVENT)
