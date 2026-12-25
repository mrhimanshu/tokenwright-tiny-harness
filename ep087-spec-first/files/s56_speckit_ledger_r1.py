"""Warehouse stock ledger: replay warehouse events into an end state."""

from collections import defaultdict, deque

__all__ = ["apply_events"]

_EVENT_TYPES = ("receive", "ship", "return", "adjust", "transfer")
_RETURNS = "RETURNS"


def apply_events(events: list[dict]) -> dict:
    """Apply warehouse events and return the end state.

    Events are applied in ascending "ts" order; ties keep their list order.
    SKUs are trimmed and uppercased. The input is not modified, and nothing
    is kept between calls.

    Event types:
        receive:  fill the oldest backorders of the SKU, add the rest at "loc".
        ship:     take from "loc"; any shortfall becomes a backorder.
        return:   add to "RETURNS", ignoring "loc".
        adjust:   set the count at "loc" to "qty" (0 is allowed).
        transfer: move from "src" to "dst"; an error if "src" is short.

    Returns:
        {"stock": {loc: {sku: qty}},
         "backorders": [{"sku": sku, "qty": qty}, ...],  # oldest first
         "errors": [original_index, ...]}                # ascending
    """
    stock = defaultdict(lambda: defaultdict(int))
    backorders = []  # every backorder, in creation order
    queues = defaultdict(deque)  # sku -> open backorders, oldest first
    errors = []

    # sorted() is stable, so equal timestamps keep their list order.
    ordered = sorted(enumerate(events), key=lambda pair: pair[1]["ts"])

    for index, event in ordered:
        kind = event.get("type")
        qty = event.get("qty")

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
            queue = queues[sku]
            while qty and queue:
                oldest = queue[0]
                filled = min(qty, oldest["qty"])
                oldest["qty"] -= filled
                qty -= filled
                if not oldest["qty"]:
                    queue.popleft()
            if qty:
                stock[event["loc"]][sku] += qty

        elif kind == "ship":
            location = stock[event["loc"]]
            taken = min(location[sku], qty)
            location[sku] -= taken
            if qty > taken:
                backorder = {"sku": sku, "qty": qty - taken}
                backorders.append(backorder)
                queues[sku].append(backorder)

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

    end_stock = {}
    for loc, counts in stock.items():
        remaining = {sku: count for sku, count in counts.items() if count}
        if remaining:
            end_stock[loc] = remaining

    return {
        "stock": end_stock,
        "backorders": [entry for entry in backorders if entry["qty"]],
        "errors": sorted(errors),
    }
