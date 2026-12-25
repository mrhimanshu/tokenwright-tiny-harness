"""Warehouse stock ledger.

apply_events() replays warehouse events and returns the end state. It keeps no
state between calls and does not modify its input.
"""

from collections import defaultdict, deque

_TYPES = ("receive", "ship", "return", "adjust", "transfer")
_RETURNS = "RETURNS"


def apply_events(events: list[dict]) -> dict:
    """Apply events in timestamp order and return the resulting ledger.

    Events with equal "ts" keep their list order. The result has the form
    {"stock": {loc: {sku: qty}},
     "backorders": [{"sku": sku, "qty": qty}, ...],  # oldest first
     "errors": [original_index, ...]}                # ascending
    """
    stock = defaultdict(lambda: defaultdict(int))
    backorders = []                # every backorder, in creation order
    pending = defaultdict(deque)   # sku -> open backorders, oldest first
    errors = []

    # sorted() is stable, so ties on "ts" keep their list order.
    for index, event in sorted(enumerate(events), key=lambda pair: pair[1]["ts"]):
        kind = event.get("type")
        if kind not in _TYPES:
            errors.append(index)
            continue

        qty = event.get("qty")
        minimum = 0 if kind == "adjust" else 1
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < minimum:
            errors.append(index)
            continue

        sku = event["sku"].strip().upper()

        if kind == "receive":
            remaining = qty
            queue = pending[sku]
            while remaining and queue:
                oldest = queue[0]
                filled = min(remaining, oldest["qty"])
                oldest["qty"] -= filled
                remaining -= filled
                if oldest["qty"] == 0:
                    queue.popleft()
            stock[event["loc"]][sku] += remaining

        elif kind == "ship":
            loc = event["loc"]
            shipped = min(qty, stock[loc][sku])
            stock[loc][sku] -= shipped
            if qty > shipped:
                backorder = {"sku": sku, "qty": qty - shipped}
                backorders.append(backorder)
                pending[sku].append(backorder)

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
        "backorders": [dict(entry) for entry in backorders if entry["qty"] > 0],
        "errors": sorted(errors),
    }
