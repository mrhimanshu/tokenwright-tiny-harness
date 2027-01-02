"""Refunds for support. Records the refund and restocks; it does not move money."""
from dataclasses import dataclass
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


@dataclass(frozen=True)
class Refund:
    order_id: str
    items: dict  # {sku: qty} covered by this refund
    subtotal: Money
    tax: Money
    total: Money
    created_at: datetime  # timezone-aware, UTC


def refund(store, order_id, items=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if None.

    Tax is the refunded goods times the order region's current rate, rounded
    half-up once per call. Refunded units go back into stock.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    remaining = {li.sku: li.qty for li in order.items}
    for previous in order.meta.get("refunds", []):
        for sku, qty in previous.items.items():
            remaining[sku] -= qty

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
        if not items:
            raise ValidationError(f"nothing left to refund on order {order_id!r}")
    elif not items:
        raise ValidationError("no items to refund")

    # Check every line before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    prices = {li.sku: li.unit_price for li in order.items}
    subtotal = total(prices[sku] * qty for sku, qty in items.items())
    tax = subtotal.times_rate(tax_rate(order.region))
    record = Refund(order.id, dict(items), subtotal, tax, subtotal + tax, datetime.now(timezone.utc))

    order.meta.setdefault("refunds", []).append(record)
    fully = all(qty == items.get(sku, 0) for sku, qty in remaining.items())
    order.status = "refunded" if fully else "partially_refunded"
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        total=record.total.plain(),
        status=order.status,
    )
    return record
