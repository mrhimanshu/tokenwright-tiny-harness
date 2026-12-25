import math


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _norm_sku(v):
    if not isinstance(v, str):
        return None
    s = v.strip().upper()
    return s or None


def _norm_qty(v, allow_zero=False):
    if isinstance(v, bool) or not isinstance(v, int):
        return None
    if v < 0 or (v == 0 and not allow_zero):
        return None
    return v


def _norm_loc(v):
    if not isinstance(v, str) or v == "":
        return None
    return v


def _add(stock, loc, sku, qty):
    loc_map = stock.setdefault(loc, {})
    loc_map[sku] = loc_map.get(sku, 0) + qty


def _remove(stock, loc, sku, qty):
    loc_map = stock[loc]
    left = loc_map[sku] - qty
    if left > 0:
        loc_map[sku] = left
    else:
        del loc_map[sku]
        if not loc_map:
            del stock[loc]


def _have(stock, loc, sku):
    return stock.get(loc, {}).get(sku, 0)


def _apply_one(ev, stock, backorders):
    """Validate and apply one event. Returns False (changing nothing) on error."""
    etype = ev.get("type")
    if etype not in ("receive", "ship", "return", "adjust", "transfer"):
        return False

    sku = _norm_sku(ev.get("sku"))
    if sku is None:
        return False

    if etype == "adjust":
        qty = _norm_qty(ev.get("qty"), allow_zero=True)
    else:
        qty = _norm_qty(ev.get("qty"))
    if qty is None:
        return False

    if etype == "receive":
        loc = _norm_loc(ev.get("loc"))
        if loc is None:
            return False
        remaining = qty
        new_bo = []
        for bo in backorders:
            if remaining > 0 and bo["sku"] == sku:
                take = min(remaining, bo["qty"])
                remaining -= take
                left = bo["qty"] - take
                if left > 0:
                    new_bo.append({"sku": sku, "qty": left})
            else:
                new_bo.append(bo)
        backorders[:] = new_bo
        if remaining > 0:
            _add(stock, loc, sku, remaining)
        return True

    if etype == "ship":
        loc = _norm_loc(ev.get("loc"))
        if loc is None:
            return False
        take = min(qty, _have(stock, loc, sku))
        if take > 0:
            _remove(stock, loc, sku, take)
        short = qty - take
        if short > 0:
            backorders.append({"sku": sku, "qty": short})
        return True

    if etype == "return":
        _add(stock, "RETURNS", sku, qty)
        return True

    if etype == "adjust":
        loc = _norm_loc(ev.get("loc"))
        if loc is None:
            return False
        if qty == 0:
            loc_map = stock.get(loc)
            if loc_map is not None and sku in loc_map:
                del loc_map[sku]
                if not loc_map:
                    del stock[loc]
        else:
            stock.setdefault(loc, {})[sku] = qty
        return True

    if etype == "transfer":
        src = _norm_loc(ev.get("src"))
        dst = _norm_loc(ev.get("dst"))
        if src is None or dst is None:
            return False
        if _have(stock, src, sku) < qty:
            return False
        _remove(stock, src, sku, qty)
        _add(stock, dst, sku, qty)
        return True

    return False


def apply_events(events: list[dict]) -> dict:
    errors = set()
    stock = {}
    backorders = []

    valid = []
    for i, ev in enumerate(events):
        if not isinstance(ev, dict) or not _is_number(ev.get("ts")):
            errors.add(i)
            continue
        valid.append((ev["ts"], i, ev))

    valid.sort(key=lambda t: (t[0], t[1]))

    for _, i, ev in valid:
        if not _apply_one(ev, stock, backorders):
            errors.add(i)

    stock_out = {}
    for loc, skus in stock.items():
        kept = {s: q for s, q in skus.items() if q > 0}
        if kept:
            stock_out[loc] = kept

    return {
        "stock": stock_out,
        "backorders": [{"sku": bo["sku"], "qty": bo["qty"]} for bo in backorders if bo["qty"] > 0],
        "errors": sorted(errors),
    }
