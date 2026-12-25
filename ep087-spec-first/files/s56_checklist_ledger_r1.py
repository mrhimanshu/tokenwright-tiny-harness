"""Warehouse stock ledger."""

from collections import defaultdict

_TYPES = ("receive", "ship", "return", "adjust", "transfer")
_RETURNS = "RETURNS"


def apply_events(events: list[dict]) -> dict:
    """Apply stock events in timestamp order and return the end state.

    The result holds the stock per location, the open backorders (oldest
    first) and the sorted original indexes of rejected events.
    The input is not modified.
    """
    stock: defaultdict = defaultdict(lambda: defaultdict(int))
    backorders: list[dict] = []
    errors: list[int] = []

    # sorted() is stable, so equal timestamps keep their list order.
    for index, event in sorted(enumerate(events), key=lambda pair: pair[1]["ts"]):
        kind = event["type"]
        if kind not in _TYPES:
            errors.append(index)
            continue

        qty = event["qty"]
        minimum = 0 if kind == "adjust" else 1
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < minimum:
            errors.append(index)
            continue

        sku = event["sku"].strip().upper()

        if kind == "receive":
            remaining = qty
            for order in backorders:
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
            stock[_RETURNS][sku] += qty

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
        held = {sku: count for sku, count in items.items() if count > 0}
        if held:
            final_stock[loc] = held

    return {
        "stock": final_stock,
        "backorders": backorders,
        "errors": sorted(errors),
    }
