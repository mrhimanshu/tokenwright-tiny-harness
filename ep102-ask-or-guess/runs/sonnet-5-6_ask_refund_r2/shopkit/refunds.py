"""Refunds for support: full or partial, with returned units going back into stock."""
from dataclasses import dataclass
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .money import Money, total


@dataclass(frozen=True)
class Refund:
    order_id: str
    items: dict  # {sku: qty} refunded by this call
    subtotal: Money
    tax: Money
    total: Money
    created_at: datetime  # timezone-aware, UTC


def refunded_total(order):
    """Everything refunded on an order so far, tax included."""
    return total(r.total for r in order.meta.get("refunds", []))


def refund(store, order_id, items=None):
    """Refund {sku: qty} from an order, or everything still outstanding if items is None.

    Records the Refund on the order and restocks the units. It does not move money.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    previous = order.meta.get("refunds", [])
    prices = {li.sku: li.unit_price for li in order.items}
    outstanding = {li.sku: li.qty for li in order.items}
    for r in previous:
        for sku, qty in r.items.items():
            outstanding[sku] -= qty

    if not any(outstanding.values()):
        raise ValidationError(f"order {order_id!r} is already fully refunded")
    if items is None:
        items = {sku: qty for sku, qty in outstanding.items() if qty}
    if not items:
        raise ValidationError("nothing to refund")

    # Check every line before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in outstanding:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > outstanding[sku]:
            raise ValidationError(f"only {outstanding[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    subtotal = total(prices[sku] * qty for sku, qty in items.items())

    # Share out the tax actually charged, not a recalculation (rates may have changed).
    # Rounding the running total means partial refunds add up to order.tax exactly.
    done_subtotal = total(r.subtotal for r in previous) + subtotal
    done_tax = Money.zero()
    if order.subtotal.cents:
        half = order.subtotal.cents // 2
        done_tax = Money((order.tax.cents * done_subtotal.cents + half) // order.subtotal.cents)
    tax = done_tax - total(r.tax for r in previous)

    record = Refund(order.id, dict(items), subtotal, tax, subtotal + tax, datetime.now(timezone.utc))
    order.meta["refunds"] = [*previous, record]
    fully = all(outstanding[sku] == items.get(sku, 0) for sku in outstanding)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)
    for sku, qty in items.items():
        store.restock(sku, qty)
    events.emit("order.refunded", order_id=order.id, customer_id=order.customer_id,
                items=dict(items), total=record.total.plain())
    return record
