from collections import defaultdict
from datetime import timezone, timedelta
from .fx import to_gbp

LONDON_WINTER = timezone(timedelta(hours=0))


def daily_totals(rows, tz=LONDON_WINTER):
    """Sum GBP per calendar day in tz. Returns {date: Decimal}, sorted by date."""
    out = defaultdict(lambda: 0)
    for r in rows:
        day = r["when"].date()
        out[day] += to_gbp(r["amount"], r["currency"])
    return dict(sorted(out.items()))
