"""Refunds against placed orders.

This records the refund and emits `order.refunded`. It does not move money or
touch stock.
"""
from dataclasses import dataclass

from . import events
from .errors import ValidationError
from .money import Money, total


@dataclass
class Refund:
    order_id: str
    items: dict  # {sku: qty}
    subtotal: Money
    tax: Money
    total: Money


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) of an order, or everything not yet refunded if None.

    Amounts come from what the order was charged. Tax is refunded pro rata, and
    refunding every item, in any number of steps, returns exactly order.total.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    previous = order.meta.get("refunds", [])
    remaining = {li.sku: li.qty for li in order.items}
    for r in previous:
        for sku, qty in r.items.items():
            remaining[sku] -= qty

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    if not items:
        raise ValidationError("no items to refund")
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")

    prices = {li.sku: li.unit_price for li in order.items}
    subtotal = total(prices[sku] * qty for sku, qty in items.items())

    # Round the cumulative tax, not each refund, so pennies never drift.
    refunded_subtotal = total(r.subtotal for r in previous) + subtotal
    tax_so_far = Money.zero()
    if order.subtotal.cents:
        # integer half-up of order.tax * refunded_subtotal / order.subtotal
        tax_so_far = Money(
            (2 * order.tax.cents * refunded_subtotal.cents + order.subtotal.cents)
            // (2 * order.subtotal.cents)
        )
    tax = tax_so_far - total(r.tax for r in previous)

    result = Refund(order.id, dict(items), subtotal, tax, subtotal + tax)
    order.meta["refunds"] = [*previous, result]
    fully = all(items.get(sku, 0) == qty for sku, qty in remaining.items())
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        total=result.total.plain(),
        status=order.status,
    )
    return result
