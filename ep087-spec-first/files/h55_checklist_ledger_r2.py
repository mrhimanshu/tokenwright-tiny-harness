import math

_TYPES = {"receive", "ship", "return", "adjust", "transfer"}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _nonblank(v):
    return isinstance(v, str) and v.strip() != ""


def _parse(ev):
    """Return a normalized tuple (type, sku, qty, ts, loc, dst) or None if invalid."""
    if not isinstance(ev, dict):
        return None

    etype = ev.get("type")
    if not isinstance(etype, str) or etype not in _TYPES:
        return None

    sku_raw = ev.get("sku")
    if not _nonblank(sku_raw):
        return None
    sku = sku_raw.strip().upper()

    qty = ev.get("qty")
    if not _is_int(qty):
        return None
    if etype == "adjust":
        if qty < 0:
            return None
    elif qty <= 0:
        return None

    ts = ev.get("ts")
    if not _is_num(ts):
        return None

    if etype == "transfer":
        src, dst = ev.get("src"), ev.get("dst")
        if not (_nonblank(src) and _nonblank(dst)):
            return None
        return (etype, sku, qty, ts, src, dst)

    if etype == "return":
        return (etype, sku, qty, ts, "RETURNS", None)

    loc = ev.get("loc")
    if not _nonblank(loc):
        return None
    return (etype, sku, qty, ts, loc, None)


def apply_events(events: list[dict]) -> dict:
    stock: dict = {}        # loc -> {sku: qty}
    backorders: list = []   # [sku, qty] entries, oldest first
    errors: set = set()

    def get_qty(loc, sku):
        return stock.get(loc, {}).get(sku, 0)

    def add_stock(loc, sku, qty):
        if qty <= 0:
            return
        bucket = stock.setdefault(loc, {})
        bucket[sku] = bucket.get(sku, 0) + qty

    def take_stock(loc, sku, qty):
        # Caller guarantees enough stock is present.
        bucket = stock[loc]
        bucket[sku] -= qty
        if bucket[sku] == 0:
            del bucket[sku]
        if not bucket:
            del stock[loc]

    def receive(loc, sku, qty):
        remaining = qty
        new_orders = []
        for bo in backorders:
            if remaining > 0 and bo[0] == sku:
                fill = min(remaining, bo[1])
                remaining -= fill
                left = bo[1] - fill
                if left > 0:
                    new_orders.append([sku, left])
            else:
                new_orders.append(bo)
        backorders[:] = new_orders
        add_stock(loc, sku, remaining)

    def ship(loc, sku, qty):
        take = min(get_qty(loc, sku), qty)
        if take > 0:
            take_stock(loc, sku, take)
        short = qty - take
        if short > 0:
            backorders.append([sku, short])

    def adjust(loc, sku, qty):
        current = get_qty(loc, sku)
        if qty > current:
            add_stock(loc, sku, qty - current)
        elif qty < current:
            take_stock(loc, sku, current - qty)

    # Validate everything up front; keep original index for tie-breaking and errors.
    parsed = []
    for idx, ev in enumerate(events):
        p = _parse(ev)
        if p is None:
            errors.add(idx)
        else:
            parsed.append((p[3], idx, p))
    parsed.sort(key=lambda t: (t[0], t[1]))

    for _ts, idx, (etype, sku, qty, _t, loc, dst) in parsed:
        if etype == "receive":
            receive(loc, sku, qty)
        elif etype == "ship":
            ship(loc, sku, qty)
        elif etype == "return":
            add_stock("RETURNS", sku, qty)  # never fills backorders
        elif etype == "adjust":
            adjust(loc, sku, qty)
        elif etype == "transfer":
            if get_qty(loc, sku) < qty:
                errors.add(idx)
            else:
                take_stock(loc, sku, qty)
                add_stock(dst, sku, qty)  # never fills backorders

    return {
        "stock": {loc: dict(skus) for loc, skus in stock.items() if skus},
        "backorders": [{"sku": s, "qty": q} for s, q in backorders],
        "errors": sorted(errors),
    }
