"""Auto-promote self-written strategies. For every file in bots/<llm>/proposals/: run the gate (runner/strategy_gate.py); pass -> bots/<llm>/live/ (the bot goes live as
a new version at the next run, no human review); fail -> bots/rejected/ with a .reason.txt. Version must be higher than the bot's current latest.
Usage: python promote.py   (run from the repo root or runner/; the workflow commits the result)"""
import json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import strategy_gate as g

BOTS = os.path.join(HERE, "..", "bots")
NAMES = {"claude": "Claude", "glm": "GLM", "chatgpt": "ChatGPT"}


def latest_version(folder, slot, bots=BOTS):
    """Highest existing version: v1 (hard-coded) or any promoted file."""
    best = 1
    d = os.path.join(bots, folder, "live")
    if os.path.isdir(d):
        for fn in os.listdir(d):
            m = g.FILE_RE.match(fn)
            if m and m.group(1) == slot:
                best = max(best, int(m.group(2)))
    return best


def promote_all(bots=BOTS, validate=g.validate_file):
    results = []
    for folder in NAMES:
        pdir = os.path.join(bots, folder, "proposals")
        if not os.path.isdir(pdir):
            continue
        for fn in sorted(os.listdir(pdir)):
            if not fn.endswith(".py"):
                continue
            src = os.path.join(pdir, fn)
            ok, probs = validate(src)
            m = g.FILE_RE.match(fn)
            if ok and int(m.group(2)) <= latest_version(folder, m.group(1), bots):
                ok, probs = False, ["version %s is not higher than the current latest (v%d)" % (m.group(2), latest_version(folder, m.group(1), bots))]
            if ok:
                os.makedirs(os.path.join(bots, folder, "live"), exist_ok=True)
                shutil.move(src, os.path.join(bots, folder, "live", fn))
                results.append((folder, fn, "PROMOTED", ""))
            else:
                rej = os.path.join(bots, "rejected"); os.makedirs(rej, exist_ok=True)
                dest = os.path.join(rej, "%s_%s" % (folder, fn))
                shutil.move(src, dest)
                open(dest + ".reason.txt", "w").write("\n".join(probs) + "\n")
                results.append((folder, fn, "REJECTED", "; ".join(probs)[:300]))
    return results


def rollback(bots=BOTS, state=os.path.join(HERE, "..", ".promoted.json"), reason="full test suite failed after promotion"):
    """Move files promoted in the last run back out to bots/rejected (used when the post-promotion test run fails)."""
    if not os.path.exists(state):
        return []
    moved = []
    for folder, fn in json.load(open(state)):
        live = os.path.join(bots, folder, "live", fn)
        if os.path.exists(live):
            os.makedirs(os.path.join(bots, "rejected"), exist_ok=True)
            dest = os.path.join(bots, "rejected", "%s_%s" % (folder, fn))
            shutil.move(live, dest); open(dest + ".reason.txt", "w").write(reason + "\n"); moved.append((folder, fn))
    os.remove(state)
    return moved


if __name__ == "__main__":
    if "--rollback" in sys.argv:
        for r in rollback():
            print("ROLLED BACK", *r)
    else:
        res = promote_all()
        json.dump([(f, n) for f, n, s, _ in res if s == "PROMOTED"], open(os.path.join(HERE, "..", ".promoted.json"), "w"))
        for r in res:
            print(*r)
