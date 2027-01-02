"""Refunds: full or partial. Called by the support tool."""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund an order.

    items=None refunds everything still refundable and returns the refunded Money
    (for a fresh order this is exactly order.total).
    items={sku: qty} refunds those units and returns goods + their share of tax
    (goods x region tax rate, rounded half-up). Refunded units go back into stock.
    """
    order = store.get_order(order_id)  # NotFound if unknown

    # Quantities bought per sku, and unit price for each sku.
    bought = {}
    price = {}
    for li in order.items:
        bought[li.sku] = bought.get(li.sku, 0) + li.qty
        price[li.sku] = li.unit_price

    # Refund bookkeeping lives in order.meta so it survives save/load.
    done = order.meta.setdefault("refunded_qty", {})
    already_cents = order.meta.get("refunded_cents", 0)
    remaining = {sku: bought[sku] - done.get(sku, 0) for sku in bought}

    # Validate everything before touching stock or order state.
    if items is None:
        request = {sku: q for sku, q in remaining.items() if q > 0}
        if not request:
            raise ValidationError(f"order {order_id} has nothing left to refund")
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} mapping")
        request = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if sku not in bought:
                raise ValidationError(f"{sku!r} is not on order {order_id}")
            if qty > remaining[sku]:
                raise ValidationError(
                    f"can only refund {remaining[sku]} of {sku!r} on order {order_id}"
                )
            request[sku] = qty

    fully_done_after = all(
        remaining[sku] - request.get(sku, 0) == 0 for sku in remaining
    )

    if fully_done_after:
        # Last refund settles the order against its total, so the ledger always
        # reconciles to order.total to the cent.
        amount = Money(order.total.cents - already_cents)
    else:
        goods = Money.zero()
        for sku, qty in request.items():
            goods = goods + price[sku] * qty
        amount = goods + goods.times_rate(tax_rate(order.region))

    # Apply.
    for sku, qty in request.items():
        store.restock(sku, qty)
        done[sku] = done.get(sku, 0) + qty
    order.meta["refunded_cents"] = already_cents + amount.cents
    order.status = "refunded" if fully_done_after else "partially_refunded"
    store.save_order(order)

    events.emit("order.refunded", order_id=order.id, amount=amount.plain())
    return amount
