import math

_KNOWN_TYPES = {"receive", "ship", "return", "adjust", "transfer"}


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and not math.isnan(x)


def _norm_sku(s):
    if not isinstance(s, str):
        return None
    code = s.strip().upper()
    return code or None


def _valid_loc(v):
    return isinstance(v, str) and v.strip() != ""


def _validate(ev):
    """Return a normalized operation dict, or None if the event is invalid."""
    if not isinstance(ev, dict):
        return None

    etype = ev.get("type")
    if not isinstance(etype, str) or etype not in _KNOWN_TYPES:
        return None

    sku = _norm_sku(ev.get("sku"))
    if sku is None:
        return None

    ts = ev.get("ts")
    if not _is_number(ts):
        return None

    qty = ev.get("qty")
    if etype == "adjust":
        if not (_is_int(qty) and qty >= 0):
            return None
    else:
        if not (_is_int(qty) and qty > 0):
            return None

    op = {"type": etype, "sku": sku, "qty": qty, "ts": ts}

    if etype in ("receive", "ship", "adjust"):
        loc = ev.get("loc")
        if not _valid_loc(loc):
            return None
        op["loc"] = loc
    elif etype == "transfer":
        src = ev.get("src")
        dst = ev.get("dst")
        if not (_valid_loc(src) and _valid_loc(dst)):
            return None
        op["src"] = src
        op["dst"] = dst
    # "return" ignores any loc field; it always goes to RETURNS.

    return op


def apply_events(events: list[dict]) -> dict:
    stock: dict[str, dict[str, int]] = {}
    backorders: list[dict] = []  # oldest first; each {"sku", "qty"}
    errors: set[int] = set()

    def add(loc, sku, n):
        if n <= 0:
            return
        stock.setdefault(loc, {})
        stock[loc][sku] = stock[loc].get(sku, 0) + n

    def remove(loc, sku, n):
        loc_map = stock.get(loc)
        if not loc_map:
            return
        new_qty = loc_map.get(sku, 0) - n
        if new_qty > 0:
            loc_map[sku] = new_qty
        else:
            loc_map.pop(sku, None)
        if not loc_map:
            stock.pop(loc, None)

    def available(loc, sku):
        return stock.get(loc, {}).get(sku, 0)

    def fill_backorders(sku, qty):
        """Fill oldest backorders for sku first; return the leftover qty."""
        remaining = qty
        kept = []
        for bo in backorders:
            if bo["sku"] == sku and remaining > 0:
                fill = min(remaining, bo["qty"])
                remaining -= fill
                left = bo["qty"] - fill
                if left > 0:
                    kept.append({"sku": sku, "qty": left})
                # fully filled backorders are dropped
            else:
                kept.append(bo)
        backorders[:] = kept
        return remaining

    valid = []
    for idx, ev in enumerate(events):
        op = _validate(ev)
        if op is None:
            errors.add(idx)
        else:
            valid.append((op["ts"], idx, op))

    # Stable by timestamp; ties keep original list order.
    valid.sort(key=lambda t: (t[0], t[1]))

    for _ts, idx, op in valid:
        etype = op["type"]
        sku = op["sku"]
        qty = op["qty"]

        if etype == "receive":
            leftover = fill_backorders(sku, qty)
            add(op["loc"], sku, leftover)

        elif etype == "ship":
            loc = op["loc"]
            take = min(qty, available(loc, sku))
            if take > 0:
                remove(loc, sku, take)
            short = qty - take
            if short > 0:
                backorders.append({"sku": sku, "qty": short})

        elif etype == "return":
            add("RETURNS", sku, qty)

        elif etype == "adjust":
            loc = op["loc"]
            if qty == 0:
                remove(loc, sku, available(loc, sku))
            else:
                stock.setdefault(loc, {})
                stock[loc][sku] = qty

        elif etype == "transfer":
            src, dst = op["src"], op["dst"]
            if available(src, sku) < qty:
                errors.add(idx)
            else:
                remove(src, sku, qty)
                add(dst, sku, qty)

    # Clean output: drop zero skus and empty locations.
    out_stock = {}
    for loc, skus in stock.items():
        clean = {sku: q for sku, q in skus.items() if q > 0}
        if clean:
            out_stock[loc] = clean

    out_backorders = [{"sku": bo["sku"], "qty": bo["qty"]} for bo in backorders if bo["qty"] > 0]

    return {
        "stock": out_stock,
        "backorders": out_backorders,
        "errors": sorted(errors),
    }
