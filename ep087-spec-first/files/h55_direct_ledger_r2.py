import math


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_number(x):
    if isinstance(x, bool):
        return False
    if isinstance(x, int):
        return True
    if isinstance(x, float):
        return not math.isnan(x)
    return False


def _norm_sku(sku):
    if not isinstance(sku, str):
        return None
    s = sku.strip().upper()
    return s if s else None


def _valid_loc(loc):
    return isinstance(loc, str) and loc != ""


def apply_events(events: list[dict]) -> dict:
    stock: dict[str, dict[str, int]] = {}
    backorders: list[dict] = []  # oldest first: {"sku": str, "qty": int}
    errors: set[int] = set()

    def have(loc, sku):
        return stock.get(loc, {}).get(sku, 0)

    def add(loc, sku, qty):
        if qty <= 0:
            return
        bucket = stock.setdefault(loc, {})
        bucket[sku] = bucket.get(sku, 0) + qty

    def take(loc, sku, qty):
        if qty <= 0:
            return
        bucket = stock.get(loc, {})
        new_val = bucket.get(sku, 0) - qty
        if new_val > 0:
            bucket[sku] = new_val
        else:
            bucket.pop(sku, None)
        if not bucket:
            stock.pop(loc, None)

    # Pre-screen: event must be a dict with a usable timestamp.
    prepared = []
    for i, ev in enumerate(events):
        if not isinstance(ev, dict):
            errors.add(i)
            continue
        ts = ev.get("ts")
        if not _is_number(ts):
            errors.add(i)
            continue
        prepared.append((ts, i, ev))

    prepared.sort(key=lambda t: (t[0], t[1]))

    for _ts, idx, ev in prepared:
        etype = ev.get("type")
        sku = _norm_sku(ev.get("sku"))
        qty = ev.get("qty")

        if sku is None:
            errors.add(idx)
            continue

        if etype == "adjust":
            if not (_is_int(qty) and qty >= 0):
                errors.add(idx)
                continue
        elif etype in ("receive", "ship", "return", "transfer"):
            if not (_is_int(qty) and qty > 0):
                errors.add(idx)
                continue
        else:
            errors.add(idx)
            continue

        # Validate location fields before mutating anything.
        if etype in ("receive", "ship", "adjust"):
            loc = ev.get("loc")
            if not _valid_loc(loc):
                errors.add(idx)
                continue

            if etype == "receive":
                remaining = qty
                new_bo = []
                for bo in backorders:
                    if remaining > 0 and bo["sku"] == sku:
                        filled = min(remaining, bo["qty"])
                        remaining -= filled
                        bo["qty"] -= filled
                        if bo["qty"] > 0:
                            new_bo.append(bo)
                    else:
                        new_bo.append(bo)
                backorders[:] = new_bo
                add(loc, sku, remaining)

            elif etype == "ship":
                shipped = min(have(loc, sku), qty)
                take(loc, sku, shipped)
                short = qty - shipped
                if short > 0:
                    backorders.append({"sku": sku, "qty": short})

            elif etype == "adjust":
                if qty == 0:
                    bucket = stock.get(loc, {})
                    bucket.pop(sku, None)
                    if not bucket:
                        stock.pop(loc, None)
                else:
                    bucket = stock.setdefault(loc, {})
                    bucket[sku] = qty

        elif etype == "return":
            add("RETURNS", sku, qty)

        elif etype == "transfer":
            src = ev.get("src")
            dst = ev.get("dst")
            if not (_valid_loc(src) and _valid_loc(dst)):
                errors.add(idx)
                continue
            if have(src, sku) < qty:
                errors.add(idx)
                continue
            take(src, sku, qty)
            add(dst, sku, qty)

    out_stock = {}
    for loc, bucket in stock.items():
        clean = {s: q for s, q in bucket.items() if q > 0}
        if clean:
            out_stock[loc] = clean

    out_backorders = [
        {"sku": bo["sku"], "qty": bo["qty"]}
        for bo in backorders
        if bo["qty"] > 0
    ]

    return {
        "stock": out_stock,
        "backorders": out_backorders,
        "errors": sorted(errors),
    }
