"""Refunds for support.

This records the refund, restocks the goods and emits events. It does not move money.
"""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


@dataclass
class Refund:
    items: dict  # {sku: qty}
    subtotal: Money
    tax: Money
    total: Money
    created_at: datetime  # timezone-aware, UTC


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    The amount is the goods at the price paid, plus tax on them at the order's regional
    rate, rounded half-up once per refund. Refunded units always go back into stock.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    remaining = Counter()
    prices = {}
    for li in order.items:
        remaining[li.sku] += li.qty
        prices[li.sku] = li.unit_price
    history = order.meta.get("refunds", [])
    for past in history:
        remaining.subtract(past.items)

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    elif not items:
        raise ValidationError("no items to refund")

    # Check every line before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund on order {order_id!r}")
        store.get_product(sku)

    subtotal = total(prices[sku] * qty for sku, qty in items.items())
    tax = subtotal.times_rate(tax_rate(order.region))
    result = Refund(dict(items), subtotal, tax, subtotal + tax, datetime.now(timezone.utc))

    for sku, qty in items.items():
        store.restock(sku, qty)
        remaining[sku] -= qty
    order.meta["refunds"] = history + [result]
    order.status = "partially_refunded" if any(remaining.values()) else "refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        total=result.total.plain(),
    )
    return result
