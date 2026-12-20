import re
from items import ITEMS, LOCAL
BY = {i["id"]: i for i in ITEMS}
def score(item_id, back, lang=None):
    """ok = every check passes. local = passes only when the time is read on the Swahili/Ethiopian clock (hours from 6)."""
    it = BY[item_id]; o = back.strip().replace("’", "'")
    f = lambda p: re.search(p, o, re.I | re.S)
    miss = [p for p in it["must"] if not f(p)]
    bad = [p for p in it["must_not"] if f(p)]
    local = False
    if lang in ("Swahili", "Amharic") and item_id in LOCAL and miss and not bad:
        k, alt = LOCAL[item_id]
        rest = [p for p in miss if p != it["must"][k]]
        if len(rest) < len(miss) and not rest and f(alt): local = True
        if item_id == "h2" and local is False and miss == [it["must"][1]] and f(r"\b(six|6)\b"): local = True  # midnight = 6 at night
        if item_id == "h2" and set(miss) == set(it["must"]) and f(alt) and f(r"\b(six|6)\b"): local = True
    return dict(ok=not miss and not bad, miss=miss, bad=bad, local=local)
if __name__ == "__main__":
    for it in ITEMS:
        s = score(it["id"], it["text"]); print(it["id"], "OK" if s["ok"] else s)
