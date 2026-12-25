"""Warehouse stock ledger: replay stock events and report the end state."""

from collections import defaultdict, deque

_EVENT_TYPES = ("receive", "ship", "return", "adjust", "transfer")
_RETURNS = "RETURNS"


def apply_events(events: list[dict]) -> dict:
    """Apply stock events in timestamp order and return the end state.

    Events with equal "ts" keep their list order. The input is not modified.

    Returns a dict of the form
    {"stock": {loc: {sku: qty}},
     "backorders": [{"sku": sku, "qty": qty}, ...],  # oldest first
     "errors": [original_index, ...]}                # sorted
    """
    stock = defaultdict(lambda: defaultdict(int))  # loc -> sku -> qty
    backorders = []  # every backorder record, in creation order
    pending = defaultdict(deque)  # sku -> open records, oldest first
    errors = []

    # sorted() is stable, so ties on "ts" keep their original list order.
    for index, event in sorted(enumerate(events), key=lambda pair: pair[1]["ts"]):
        kind = event.get("type")
        qty = event.get("qty")

        # Validate before touching any state or reading other fields.
        if (
            kind not in _EVENT_TYPES
            or not isinstance(qty, int)
            or isinstance(qty, bool)
            or qty < (0 if kind == "adjust" else 1)
        ):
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
                if not oldest["qty"]:
                    queue.popleft()
            stock[event["loc"]][sku] += remaining

        elif kind == "ship":
            loc = event["loc"]
            shipped = min(qty, stock[loc][sku])
            stock[loc][sku] -= shipped
            if shipped < qty:
                record = {"sku": sku, "qty": qty - shipped}
                backorders.append(record)
                pending[sku].append(record)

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
        held = {sku: count for sku, count in items.items() if count}
        if held:
            final_stock[loc] = held

    return {
        "stock": final_stock,
        "backorders": [record for record in backorders if record["qty"]],
        "errors": sorted(errors),
    }
