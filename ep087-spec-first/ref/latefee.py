from datetime import date, timedelta
def late_fee(due, returned, item_type, closed=frozenset()):
    if item_type not in ("book", "dvd"): raise ValueError
    rate, cap = (20, 1000) if item_type == "book" else (100, 3000)
    shut = lambda d: d.weekday() == 6 or d in closed
    while shut(due): due += timedelta(days=1)
    if returned <= due: return 0
    n = sum(1 for k in range(1, (returned - due).days + 1) if not shut(due + timedelta(days=k)))
    if n <= 2: return 0
    return min(cap, n * rate)
