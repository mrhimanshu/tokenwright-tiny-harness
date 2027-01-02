"""Refunds: full or partial, tax-inclusive. Called by support tooling.

Refunded units go back into stock. Refund state lives in order.meta:
  refunded_qty    {sku: qty already refunded}
  refunded_cents  total already refunded, tax included
"""
from . import events
from .errors import ValidationError
from .models import LineItem
from .money import Money
from .pricing import compute_totals

PARTIALLY_REFUNDED = "partially_refunded"
REFUNDED = "refunded"


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still refundable if items is None.

    Returns the updated order. Emits one `order.refunded` event, plus a `stock.restocked`
    event (via store.restock) for each refunded sku. Validation happens before any change.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id} is cancelled")

    ordered = {}
    by_sku = {}
    for li in order.items:
        ordered[li.sku] = ordered.get(li.sku, 0) + li.qty
        by_sku[li.sku] = li

    already = dict(order.meta.get("refunded_qty", {}))
    refunded_cents = order.meta.get("refunded_cents", 0)
    remaining = {sku: qty - already.get(sku, 0) for sku, qty in ordered.items()}
    remaining = {sku: qty for sku, qty in remaining.items() if qty > 0}
    if not remaining:
        raise ValidationError(f"order {order_id} has nothing left to refund")

    if items is None:
        request = dict(remaining)
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} dict")
        request = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad quantity for {sku!r}")
            if sku not in ordered:
                raise ValidationError(f"{sku!r} is not on order {order_id}")
            if qty > remaining.get(sku, 0):
                raise ValidationError(f"only {remaining.get(sku, 0)} of {sku!r} left to refund")
            request[sku] = qty

    for sku in request:
        store.get_product(sku)  # fail before touching anything if a product is gone

    if request == remaining:
        # Refunding everything still outstanding: take the exact remainder so that
        # rounding across partial refunds can never leave a cent owed or over-refunded.
        amount = order.total - Money(refunded_cents)
    else:
        amount = Money.zero()
        for sku, qty in request.items():
            _, _, line_total = compute_totals([LineItem(sku, qty, by_sku[sku].unit_price)], order.region)
            amount = amount + line_total
        if refunded_cents + amount.cents > order.total.cents:
            raise ValidationError(f"refund of {amount} exceeds what is left on order {order_id}")

    for sku, qty in request.items():
        already[sku] = already.get(sku, 0) + qty
        store.restock(sku, qty)

    fully_refunded = all(already.get(sku, 0) >= qty for sku, qty in ordered.items())
    order.meta["refunded_qty"] = already
    order.meta["refunded_cents"] = refunded_cents + amount.cents
    order.status = REFUNDED if fully_refunded else PARTIALLY_REFUNDED
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(request),
        status=order.status,
    )
    return order
