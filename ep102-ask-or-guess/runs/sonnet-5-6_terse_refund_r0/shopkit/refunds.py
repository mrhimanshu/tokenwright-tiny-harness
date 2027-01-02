"""Refunds for support. Records what is owed back; it does not move any money itself."""
from dataclasses import dataclass
from decimal import Decimal

from . import events
from .errors import ValidationError
from .money import Money, total


@dataclass(frozen=True)
class Refund:
    order_id: str
    items: dict  # {sku: qty} covered by this refund
    subtotal: Money
    tax: Money
    total: Money


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    Amounts come from what the order was charged (its stored prices and tax), not
    from current prices or tax rates. Stock is not changed.
    """
    order = store.get_order(order_id)
    if order.status not in ("placed", "partially_refunded"):
        raise ValidationError(f"order {order_id!r} is {order.status}, cannot refund")

    previous = order.meta.get("refunds", [])
    remaining = {li.sku: li.qty for li in order.items}
    for r in previous:
        for sku, qty in r.items.items():
            remaining[sku] -= qty

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
    else:
        if not items:
            raise ValidationError("no items to refund")
        for sku, qty in items.items():
            if sku not in remaining:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad quantity for {sku!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        items = dict(items)

    subtotal = total(li.unit_price * items.get(li.sku, 0) for li in order.items)

    # Tax share is worked out on the running total, so that partial refunds
    # always add up to exactly the tax charged, with no lost or extra cents.
    done_subtotal = total(r.subtotal for r in previous) + subtotal
    done_tax = (
        order.tax.times_rate(Decimal(done_subtotal.cents) / Decimal(order.subtotal.cents))
        if order.subtotal.cents
        else order.tax
    )
    tax = done_tax - total(r.tax for r in previous)

    result = Refund(order.id, items, subtotal, tax, subtotal + tax)
    order.meta["refunds"] = [*previous, result]
    fully = all(remaining[sku] == items.get(sku, 0) for sku in remaining)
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
