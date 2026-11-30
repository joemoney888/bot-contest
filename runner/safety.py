"""Account picking and order safety. Pure checks plus one async resolver. Never touches live accounts."""
import contest_config as k


class SafetyError(Exception):
    pass


def pick_account(accounts, llm, cfg):
    """The single DEMO account whose id ends in the LLM's configured 4 digits. Raise otherwise."""
    tail = str(cfg[llm])
    hits = [a for a in accounts if str(a["ctidTraderAccountId"]).endswith(tail)]
    if len(hits) != 1:
        raise SafetyError("expected exactly one account ending %s for %s, found %d" % (tail, llm, len(hits)))
    if hits[0].get("isLive"):
        raise SafetyError("refusing a live account")
    return hits[0]["ctidTraderAccountId"]


def verify_trader(trader_payload, cfg):
    """After authorising the account: broker must be the configured one and the account a demo."""
    t = trader_payload.get("trader", {})
    if t.get("brokerName") != cfg.get("broker"):
        raise SafetyError("broker is %r, expected %r" % (t.get("brokerName"), cfg.get("broker")))
    if t.get("isLimitedRisk") is True:
        raise SafetyError("limited-risk account not supported")
    return t


def check_order(label, llm, symbol_name, account_llm):
    """Label must be well formed, belong to the account's LLM, and its slot must match the symbol."""
    lab_llm, slot, _ = k.parse_label(label)
    if lab_llm != llm or llm != account_llm:
        raise SafetyError("label %s does not belong to account of %s" % (label, account_llm))
    if k.SLOT_SYMBOL[slot] != symbol_name:
        raise SafetyError("slot %s trades %s, not %s" % (slot, k.SLOT_SYMBOL[slot], symbol_name))
    return slot


async def resolve(link, c, client_id, secret, token, llm, cfg):
    """Authorise the app, pick this LLM's account, authorise it, verify broker. Returns (account_id, trader)."""
    await link.call(c.APP_AUTH_REQ, {"clientId": client_id, "clientSecret": secret}, c.APP_AUTH_RES)
    acc = await link.call(c.ACC_LIST_REQ, {"accessToken": token}, c.ACC_LIST_RES)
    aid = pick_account(acc.get("ctidTraderAccount", []), llm, cfg)
    await link.call(c.ACC_AUTH_REQ, {"ctidTraderAccountId": aid, "accessToken": token}, c.ACC_AUTH_RES)
    tr = await link.call(c.TRADER_REQ, {"ctidTraderAccountId": aid}, c.TRADER_RES)
    return aid, verify_trader(tr, cfg)
