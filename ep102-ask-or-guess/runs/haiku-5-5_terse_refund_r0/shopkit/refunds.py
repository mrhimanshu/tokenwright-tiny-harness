"""Refunds: return some or all of an order's items to the customer (called by support)."""
from . import events
from .errors import ValidationError
from .models import LineItem
from .money import Money
from .pricing import compute_totals

PARTIALLY_REFUNDED = "partially_refunded"
REFUNDED = "refunded"


def refund(store, order_id, items=None):
    """Refund part or all of an order and restock the returned units.

    items is a cart-style dict {sku: qty} of units to return. None refunds everything
    not already refunded. Returns the refund amount as Money (tax included).
    Refunded quantities and amounts are tracked in order.meta so repeat refunds
    can't exceed what was bought.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")
    if order.status == REFUNDED:
        raise ValidationError(f"order {order_id!r} is already fully refunded")

    ordered = {}
    unit_price = {}
    for li in order.items:
        ordered[li.sku] = ordered.get(li.sku, 0) + li.qty
        unit_price[li.sku] = li.unit_price
    done = order.meta.setdefault("refunded_qty", {})
    remaining = {sku: qty - done.get(sku, 0) for sku, qty in ordered.items()}

    if items is None:
        to_refund = {sku: q for sku, q in remaining.items() if q > 0}
    else:
        to_refund = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad quantity for {sku!r}")
            if sku not in ordered:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            to_refund[sku] = qty
    if not to_refund:
        raise ValidationError(f"nothing left to refund on order {order_id!r}")

    # Tax is computed on the returned lines with the order's region rate.
    lines = [LineItem(sku, qty, unit_price[sku]) for sku, qty in to_refund.items()]
    _subtotal, _tax, amount = compute_totals(lines, order.region)

    fully_refunded = all(remaining[sku] == to_refund.get(sku, 0) for sku in ordered)
    if fully_refunded:
        # Settle the exact remainder so cent rounding on partial lines can't drift.
        amount = order.total - Money(order.meta.get("refunded_cents", 0))
    # Validation is done; now apply.
    for sku, qty in to_refund.items():
        done[sku] = done.get(sku, 0) + qty
        store.restock(sku, qty)
    order.meta["refunded_cents"] = order.meta.get("refunded_cents", 0) + amount.cents
    order.status = REFUNDED if fully_refunded else PARTIALLY_REFUNDED
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        amount=amount.plain(),
        items=dict(to_refund),
        status=order.status,
    )
    return amount
