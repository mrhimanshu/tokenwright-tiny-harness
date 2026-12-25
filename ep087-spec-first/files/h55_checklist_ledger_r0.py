import math

_TYPES = ("receive", "ship", "return", "adjust", "transfer")


def _norm_sku(raw):
    if not isinstance(raw, str):
        return None
    sku = raw.strip().upper()
    return sku or None


def _norm_loc(raw):
    if isinstance(raw, str) and raw.strip():
        return raw
    return None


def _qty(raw, allow_zero=False):
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None
    if raw < 0 or (raw == 0 and not allow_zero):
        return None
    return raw


def _ts_ok(raw):
    return (isinstance(raw, (int, float))
            and not isinstance(raw, bool)
            and math.isfinite(raw))


def apply_events(events: list[dict]) -> dict:
    stock = {}        # loc -> {sku: qty}, no zero entries
    backorders = []   # [sku, qty], oldest first
    errors = set()

    def available(loc, sku):
        return stock.get(loc, {}).get(sku, 0)

    def add(loc, sku, n):
        if n <= 0:
            return
        bucket = stock.setdefault(loc, {})
        bucket[sku] = bucket.get(sku, 0) + n

    def take(loc, sku, n):
        # caller guarantees n <= available(loc, sku)
        bucket = stock[loc]
        bucket[sku] -= n
        if bucket[sku] == 0:
            del bucket[sku]
        if not bucket:
            del stock[loc]

    def set_count(loc, sku, n):
        bucket = stock.get(loc, {})
        if n:
            bucket[sku] = n
            stock[loc] = bucket
        else:
            bucket.pop(sku, None)
            if bucket:
                stock[loc] = bucket
            else:
                stock.pop(loc, None)

    def receive(sku, n, loc):
        remaining = n
        kept = []
        for bo in backorders:
            if remaining and bo[0] == sku:
                fill = min(remaining, bo[1])
                remaining -= fill
                if bo[1] - fill > 0:
                    kept.append([sku, bo[1] - fill])
            else:
                kept.append(bo)
        backorders[:] = kept
        add(loc, sku, remaining)

    # Validate and order: keep only events with a usable ts, sort stably by ts.
    usable = []
    for i, ev in enumerate(events):
        if not isinstance(ev, dict) or not _ts_ok(ev.get("ts")):
            errors.add(i)
            continue
        usable.append((ev["ts"], i, ev))
    usable.sort(key=lambda t: (t[0], t[1]))

    for _ts, idx, ev in usable:
        etype = ev.get("type")
        sku = _norm_sku(ev.get("sku"))
        if etype not in _TYPES or sku is None:
            errors.add(idx)
            continue

        qty = _qty(ev.get("qty"), allow_zero=(etype == "adjust"))
        if qty is None:
            errors.add(idx)
            continue

        if etype == "receive":
            loc = _norm_loc(ev.get("loc"))
            if loc is None:
                errors.add(idx)
                continue
            receive(sku, qty, loc)

        elif etype == "ship":
            loc = _norm_loc(ev.get("loc"))
            if loc is None:
                errors.add(idx)
                continue
            taken = min(available(loc, sku), qty)
            if taken:
                take(loc, sku, taken)
            if qty - taken > 0:
                backorders.append([sku, qty - taken])

        elif etype == "return":
            add("RETURNS", sku, qty)

        elif etype == "adjust":
            loc = _norm_loc(ev.get("loc"))
            if loc is None:
                errors.add(idx)
                continue
            set_count(loc, sku, qty)

        elif etype == "transfer":
            src = _norm_loc(ev.get("src"))
            dst = _norm_loc(ev.get("dst"))
            if src is None or dst is None:
                errors.add(idx)
                continue
            if available(src, sku) < qty:
                errors.add(idx)
                continue
            take(src, sku, qty)
            add(dst, sku, qty)

    stock_out = {loc: dict(bucket) for loc, bucket in stock.items() if bucket}
    backorder_out = [{"sku": s, "qty": q} for s, q in backorders if q > 0]
    return {
        "stock": stock_out,
        "backorders": backorder_out,
        "errors": sorted(errors),
    }
