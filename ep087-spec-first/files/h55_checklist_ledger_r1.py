import math

RETURNS = "RETURNS"
_TYPES = frozenset({"receive", "ship", "return", "adjust", "transfer"})


def _norm_sku(value):
    if not isinstance(value, str):
        return None
    code = value.strip().upper()
    return code or None


def _valid_loc(value):
    return isinstance(value, str) and value.strip() != ""


def _valid_ts(value):
    return (isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value))


def _valid_qty(value, allow_zero):
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or (value == 0 and not allow_zero):
        return None
    return value


def apply_events(events: list[dict]) -> dict:
    stock: dict[str, dict[str, int]] = {}   # loc -> sku -> qty
    backorders: list[list] = []              # [sku, qty], oldest first
    errors: set[int] = set()

    def available(loc, sku):
        return stock.get(loc, {}).get(sku, 0)

    def add(loc, sku, n):
        if n <= 0:
            return
        bucket = stock.setdefault(loc, {})
        bucket[sku] = bucket.get(sku, 0) + n

    def remove(loc, sku, n):
        # caller guarantees 0 < n <= available(loc, sku)
        bucket = stock[loc]
        left = bucket[sku] - n
        if left > 0:
            bucket[sku] = left
        else:
            del bucket[sku]
            if not bucket:
                del stock[loc]

    # Validate envelope fields and establish processing order.
    queue = []
    for index, ev in enumerate(events):
        if not isinstance(ev, dict) or not _valid_ts(ev.get("ts")):
            errors.add(index)
            continue
        queue.append((ev["ts"], index, ev))
    queue.sort(key=lambda t: (t[0], t[1]))

    for _, index, ev in queue:
        kind = ev.get("type")
        sku = _norm_sku(ev.get("sku"))
        if not isinstance(kind, str) or kind not in _TYPES or sku is None:
            errors.add(index)
            continue

        qty = _valid_qty(ev.get("qty"), allow_zero=(kind == "adjust"))
        if qty is None:
            errors.add(index)
            continue

        if kind == "return":
            add(RETURNS, sku, qty)

        elif kind == "receive":
            loc = ev.get("loc")
            if not _valid_loc(loc):
                errors.add(index)
                continue
            remaining = qty
            kept = []
            for bo_sku, bo_qty in backorders:
                if remaining and bo_sku == sku:
                    filled = min(remaining, bo_qty)
                    remaining -= filled
                    if bo_qty > filled:
                        kept.append([bo_sku, bo_qty - filled])
                else:
                    kept.append([bo_sku, bo_qty])
            backorders = kept
            add(loc, sku, remaining)

        elif kind == "ship":
            loc = ev.get("loc")
            if not _valid_loc(loc):
                errors.add(index)
                continue
            taken = min(qty, available(loc, sku))
            if taken:
                remove(loc, sku, taken)
            if qty > taken:
                backorders.append([sku, qty - taken])

        elif kind == "adjust":
            loc = ev.get("loc")
            if not _valid_loc(loc):
                errors.add(index)
                continue
            current = available(loc, sku)
            if qty > current:
                add(loc, sku, qty - current)
            elif qty < current:
                remove(loc, sku, current - qty)

        elif kind == "transfer":
            src, dst = ev.get("src"), ev.get("dst")
            if not (_valid_loc(src) and _valid_loc(dst)):
                errors.add(index)
                continue
            if available(src, sku) < qty:
                errors.add(index)
                continue
            remove(src, sku, qty)
            add(dst, sku, qty)

    stock_out = {}
    for loc in sorted(stock):
        items = {s: n for s, n in sorted(stock[loc].items()) if n > 0}
        if items:
            stock_out[loc] = items

    return {
        "stock": stock_out,
        "backorders": [{"sku": s, "qty": n} for s, n in backorders if n > 0],
        "errors": sorted(errors),
    }
