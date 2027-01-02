"""Refunds for support. Returned units always go back into stock."""
from dataclasses import dataclass
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


@dataclass
class Refund:
    order_id: str
    items: dict  # {sku: qty} returned by this refund
    subtotal: Money
    tax: Money
    total: Money
    created_at: datetime  # timezone-aware, UTC


def refund(store, order_id, items=None, now=None):
    """Refund {sku: qty} from an order, or everything not yet refunded if items is None.

    A partial refund is the goods plus tax at the region's rate, rounded half-up.
    The refund that returns the last units pays out exactly what is left of the
    order total, so refunds always add up to what the customer was charged.
    Past refunds are kept in order.meta["refunds"].
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    left, prices = {}, {}
    for li in order.items:
        left[li.sku] = left.get(li.sku, 0) + li.qty
        prices[li.sku] = li.unit_price
    history = order.meta.get("refunds", [])
    for past in history:
        for sku, qty in past.items.items():
            left[sku] -= qty

    if not any(left.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")
    if items is None:
        items = {sku: qty for sku, qty in left.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")

    # Check every line before changing anything.
    for sku, qty in items.items():
        if sku not in left:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > left[sku]:
            raise ValidationError(f"only {left[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    subtotal = total(prices[sku] * qty for sku, qty in items.items())
    unrefunded = order.total - total(r.total for r in history)
    if all(items.get(sku, 0) == qty for sku, qty in left.items()):
        amount = unrefunded
        tax = order.tax - total(r.tax for r in history)
    else:
        tax = subtotal.times_rate(tax_rate(order.region))
        amount = min(subtotal + tax, unrefunded)
        tax = amount - subtotal

    record = Refund(order.id, dict(items), subtotal, tax, amount, now or datetime.now(timezone.utc))
    order.meta.setdefault("refunds", []).append(record)
    fully = all(items.get(sku, 0) == qty for sku, qty in left.items())
    order.status = "refunded" if fully else "partially_refunded"
    for sku, qty in record.items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(record.items),
        total=amount.plain(),
        status=order.status,
    )
    return record
