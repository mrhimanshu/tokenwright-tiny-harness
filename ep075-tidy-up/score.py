import re
from items import ITEMS
from items_hard import HARD
ALLI = ITEMS + HARD
BY = {i["id"]: i for i in ALLI}
PRE = re.compile(r"^\s*(here('| i)s|here are|sure|certainly|cleaned|okay,? here|i've|i have)\b", re.I)

def score(item_id, out):
    it = BY[item_id]
    o = out.strip()
    miss = [p for p in it["must"] if not re.search(p, o, re.I | re.M)]
    bad = [p for p in it["must_not"] if re.search(p, o, re.I | re.M)]
    win, wout = len(it["text"].split()), len(o.split())
    bloat = wout > 1.6 * win + 6
    chatter = bool(PRE.search(o))
    return dict(ok=not miss and not bad and not bloat, miss=miss, bad=bad, bloat=bloat, chatter=chatter, w_in=win, w_out=wout)
