"""Warehouse stock ledger."""

from collections import defaultdict

_TYPES = ("receive", "ship", "return", "adjust", "transfer")
_RETURNS = "RETURNS"


def apply_events(events: list[dict]) -> dict:
    """Apply stock events in timestamp order and return the end state.

    The result holds "stock" ({loc: {sku: qty}}), "backorders" (oldest first)
    and "errors" (sorted indexes into the original list). The input is not
    modified.
    """
    stock: defaultdict = defaultdict(lambda: defaultdict(int))
    backorders: list[dict] = []
    errors: list[int] = []

    # sorted() is stable, so equal timestamps keep their list order.
    for index, event in sorted(enumerate(events), key=lambda pair: pair[1]["ts"]):
        kind = event.get("type")
        qty = event.get("qty")
        minimum = 0 if kind == "adjust" else 1

        if (
            kind not in _TYPES
            or not isinstance(qty, int)
            or isinstance(qty, bool)
            or qty < minimum
        ):
            errors.append(index)
            continue

        sku = event["sku"].strip().upper()

        if kind == "receive":
            remaining = qty
            still_open = []
            for order in backorders:
                if order["sku"] == sku:
                    filled = min(remaining, order["qty"])
                    order["qty"] -= filled
                    remaining -= filled
                if order["qty"] > 0:
                    still_open.append(order)
            backorders = still_open
            stock[event["loc"]][sku] += remaining

        elif kind == "ship":
            shelf = stock[event["loc"]]
            shipped = min(qty, shelf[sku])
            shelf[sku] -= shipped
            if shipped < qty:
                backorders.append({"sku": sku, "qty": qty - shipped})

        elif kind == "return":
            stock[_RETURNS][sku] += qty

        elif kind == "adjust":
            stock[event["loc"]][sku] = qty

        else:  # transfer
            source = stock[event["src"]]
            if source[sku] < qty:
                errors.append(index)
                continue
            source[sku] -= qty
            stock[event["dst"]][sku] += qty

    final_stock = {}
    for loc, shelf in stock.items():
        held = {sku: count for sku, count in shelf.items() if count > 0}
        if held:
            final_stock[loc] = held

    return {
        "stock": final_stock,
        "backorders": backorders,
        "errors": sorted(errors),
    }
