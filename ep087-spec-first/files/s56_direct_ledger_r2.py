"""Warehouse stock ledger."""

from collections import defaultdict

RETURNS = "RETURNS"
_TYPES = ("receive", "ship", "return", "adjust", "transfer")


def apply_events(events: list[dict]) -> dict:
    """Apply stock events in timestamp order and return the end state.

    Returns {"stock": {loc: {sku: qty}},
             "backorders": [{"sku": ..., "qty": ...}, ...],  # oldest first
             "errors": [original indexes, sorted]}

    The input list and its dicts are not modified.
    """
    stock = defaultdict(lambda: defaultdict(int))  # loc -> sku -> qty
    backorders = []  # open backorders, oldest first
    errors = []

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
            for order in backorders:
                if remaining == 0:
                    break
                if order["sku"] == sku:
                    filled = min(remaining, order["qty"])
                    order["qty"] -= filled
                    remaining -= filled
            backorders = [order for order in backorders if order["qty"] > 0]
            stock[event["loc"]][sku] += remaining

        elif kind == "ship":
            loc = event["loc"]
            shipped = min(qty, stock[loc][sku])
            stock[loc][sku] -= shipped
            if shipped < qty:
                backorders.append({"sku": sku, "qty": qty - shipped})

        elif kind == "return":
            stock[RETURNS][sku] += qty

        elif kind == "adjust":
            stock[event["loc"]][sku] = qty

        else:  # transfer
            src, dst = event["src"], event["dst"]
            if stock[src][sku] < qty:
                errors.append(index)
                continue
            stock[src][sku] -= qty
            stock[dst][sku] += qty

    final_stock = {}
    for loc, items in stock.items():
        remaining_items = {sku: count for sku, count in items.items() if count > 0}
        if remaining_items:
            final_stock[loc] = remaining_items

    return {
        "stock": final_stock,
        "backorders": backorders,
        "errors": sorted(errors),
    }
