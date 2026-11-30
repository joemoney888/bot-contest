"""Contest constants and config loader. Account numbers are never stored in full: only the last 4 digits."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "..", "config", "accounts.json")
RISK_GBP = 500.0                      # 1R, charter
SLOT_SYMBOL = {"A": "GBPUSD", "B": "XAUUSD", "C": "#USNDAQ100"}
LLMS = ("GLM", "Claude", "ChatGPT")
LABEL_RE = re.compile(r"^(GLM|Claude|ChatGPT)-([ABC])-v(\d+)$")
DAILY_STOP_R = -3.0
KILL_R = -15.0
# Open API enums (ProtoOAOrderType MARKET = 1, ProtoOATradeSide BUY = 1 / SELL = 2): check against the docs before the first live order.
ORDER_MARKET, SIDE_BUY, SIDE_SELL = 1, 1, 2
NEW_ORDER_REQ, EXECUTION_EVENT, CLOSE_POSITION_REQ = 2106, 2126, 2111
DEAL_LIST_REQ, DEAL_LIST_RES = 2133, 2134


def load_config(path=CONFIG):
    with open(path) as f:
        cfg = json.load(f)
    for llm in LLMS:
        if not re.fullmatch(r"\d{4}", str(cfg.get(llm, ""))):
            raise ValueError("config must hold exactly 4 digits for %s" % llm)
    return cfg


def parse_label(label):
    """'Claude-A-v1' -> ('Claude', 'A', 1); raises ValueError for anything else."""
    m = LABEL_RE.match(label or "")
    if not m:
        raise ValueError("invalid label: %r" % (label,))
    return m.group(1), m.group(2), int(m.group(3))


def same_bot(a, b):
    """True if two labels are versions of the same LLM's slot bot (e.g. GLM-A-v1 and GLM-A-v2). Risk limits are per bot, not per version."""
    try:
        return parse_label(a)[:2] == parse_label(b)[:2]
    except ValueError:
        return False
