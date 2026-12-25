"""Warehouse stock ledger."""

RETURNS = "RETURNS"
_TYPES = ("receive", "ship", "return", "adjust", "transfer")


def apply_events(events: list[dict]) -> dict:
    """Apply stock events in timestamp order and return the end state."""
    stock: dict[str, dict[str, int]] = {}
    backorders: list[dict] = []  # oldest first
    errors: list[int] = []

    def count(loc: str, sku: str) -> int:
        return stock.get(loc, {}).get(sku, 0)

    def set_count(loc: str, sku: str, qty: int) -> None:
        if qty:
            stock.setdefault(loc, {})[sku] = qty
        elif loc in stock:
            stock[loc].pop(sku, None)
            if not stock[loc]:
                del stock[loc]

    def add(loc: str, sku: str, qty: int) -> None:
        set_count(loc, sku, count(loc, sku) + qty)

    def fill_backorders(sku: str, qty: int) -> int:
        """Fill open backorders for sku and return the quantity left over."""
        for order in backorders:
            if qty and order["sku"] == sku:
                filled = min(qty, order["qty"])
                order["qty"] -= filled
                qty -= filled
        backorders[:] = [order for order in backorders if order["qty"]]
        return qty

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
            add(event["loc"], sku, fill_backorders(sku, qty))
        elif kind == "ship":
            loc = event["loc"]
            shipped = min(qty, count(loc, sku))
            add(loc, sku, -shipped)
            if shipped < qty:
                backorders.append({"sku": sku, "qty": qty - shipped})
        elif kind == "return":
            add(RETURNS, sku, qty)
        elif kind == "adjust":
            set_count(event["loc"], sku, qty)
        else:  # transfer
            src, dst = event["src"], event["dst"]
            if count(src, sku) < qty:
                errors.append(index)
                continue
            add(src, sku, -qty)
            add(dst, sku, qty)

    return {"stock": stock, "backorders": backorders, "errors": sorted(errors)}
