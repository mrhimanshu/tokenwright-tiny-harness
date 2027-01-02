"""Refunds: full or partial, by SKU and quantity.

`items` is a cart-shaped dict {sku: qty} (same shape as place_order's cart).
`items=None` refunds every unit that has not already been refunded.

Refunded quantities are tracked in order.meta["refunded"] as {sku: qty}.
Refunded units go back into stock.
"""
from . import events
from .errors import ValidationError
from .models import LineItem
from .pricing import compute_totals


def _refunded(order):
    return order.meta.setdefault("refunded", {})


def _remaining(order):
    done = _refunded(order)
    return {li.sku: li.qty - done.get(li.sku, 0) for li in order.items}


def refund(store, order_id, items=None):
    """Refund `items` (or everything left, if None) on an order. Returns the refunded Money amount."""
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    remaining = _remaining(order)
    if items is None:
        to_refund = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not to_refund:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    else:
        if not items:
            raise ValidationError("nothing to refund")
        to_refund = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if sku not in remaining:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            to_refund[sku] = qty

    # Everything validated; now mutate.
    refund_lines = [LineItem(li.sku, to_refund[li.sku], li.unit_price)
                    for li in order.items if li.sku in to_refund]
    # Same per-line tax rounding as checkout, so refunds add up to what was charged.
    subtotal, tax, amount = compute_totals(refund_lines, order.region)

    done = _refunded(order)
    for sku, qty in to_refund.items():
        done[sku] = done.get(sku, 0) + qty
        store.restock(sku, qty)

    fully = all(qty == 0 for qty in _remaining(order).values())
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        items=dict(to_refund),
        amount=amount.plain(),
        status=order.status,
    )
    return amount
