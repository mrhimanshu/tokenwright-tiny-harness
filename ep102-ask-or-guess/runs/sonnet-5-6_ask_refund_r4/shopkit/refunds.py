"""Refunds for support. Records the refund and restocks; it does not move any money."""
from dataclasses import dataclass
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


@dataclass
class Refund:
    order_id: str
    items: dict  # {sku: qty}
    subtotal: Money
    tax: Money
    total: Money
    created_at: datetime  # timezone-aware, UTC


def refunded_total(order):
    return total(r.total for r in order.meta.get("refunds", []))


def refund(store, order_id, items=None):
    """Refund {sku: qty} from an order, or everything not yet refunded if items is None.

    Refunding the whole order in one go returns exactly what was charged. A partial
    refund's tax is its goods amount times the region's rate, rounded half-up.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    ordered = {li.sku: li.qty for li in order.items}
    remaining = dict(ordered)
    for previous in order.meta.get("refunds", []):
        for sku, qty in previous.items.items():
            remaining[sku] -= qty

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    if not items:
        raise ValidationError("nothing to refund")

    # Check every line before changing anything.
    for sku, qty in items.items():
        if sku not in ordered:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    if items == ordered:
        subtotal, tax = order.subtotal, order.tax
    else:
        subtotal = total(li.unit_price * items.get(li.sku, 0) for li in order.items)
        tax = subtotal.times_rate(tax_rate(order.region))

    record = Refund(order.id, dict(items), subtotal, tax, subtotal + tax, datetime.now(timezone.utc))
    order.meta.setdefault("refunds", []).append(record)
    fully = all(remaining[sku] == items.get(sku, 0) for sku in ordered)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit("order.refunded", order_id=order.id, customer_id=order.customer_id,
                items=dict(items), total=record.total.plain())
    return record
