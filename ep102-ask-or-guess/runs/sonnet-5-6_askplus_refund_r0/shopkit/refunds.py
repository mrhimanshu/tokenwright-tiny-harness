"""Refunds for support. This records the refund and emits events; it does not move money."""
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .models import Refund
from .money import total
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund {sku: qty} from an order, or everything not yet refunded if items is None.

    Tax is this refund's goods amount times the order's regional rate, rounded
    half-up to the cent. Refunded units go back into stock. Returns the Refund.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    remaining = {li.sku: li.qty for li in order.items}
    for past in order.refunds:
        for sku, qty in past.items.items():
            remaining[sku] -= qty

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")

    # Check everything before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if type(qty) is not int or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    prices = {li.sku: li.unit_price for li in order.items}
    goods = total(prices[sku] * qty for sku, qty in items.items())
    tax = goods.times_rate(tax_rate(order.region))
    record = Refund(dict(items), goods, tax, goods + tax, datetime.now(timezone.utc))

    for sku, qty in items.items():
        store.restock(sku, qty)
        remaining[sku] -= qty
    order.refunds.append(record)
    order.status = "partially_refunded" if any(remaining.values()) else "refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(record.items),
        tax=record.tax.plain(),
        total=record.total.plain(),
        status=order.status,
    )
    return record
