"""Refunds: full or partial, repeatable until everything on the order has been returned."""
from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate

REFUNDED_KEY = "refunded"  # order.meta[REFUNDED_KEY] = {sku: qty already refunded}


def _refunded(order):
    return order.meta.setdefault(REFUNDED_KEY, {})


def _plan(store, order, items):
    """Work out which (line, qty) pairs to refund, validating everything before anything changes."""
    refunded = _refunded(order)
    purchased = {li.sku: li for li in order.items}
    if items is None:
        plan = [
            (purchased[sku], li.qty - refunded.get(sku, 0))
            for sku, li in purchased.items()
            if li.qty - refunded.get(sku, 0) > 0
        ]
        if not plan:
            raise ValidationError(f"order {order.id!r} has nothing left to refund")
        return plan

    if not isinstance(items, dict) or not items:
        raise ValidationError("items must be a non-empty {sku: qty} mapping, or None for a full refund")
    plan = []
    for sku, qty in items.items():
        if sku not in purchased:
            raise ValidationError(f"{sku!r} is not on order {order.id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad refund quantity for {sku!r}")
        outstanding = purchased[sku].qty - refunded.get(sku, 0)
        if qty > outstanding:
            raise ValidationError(f"can only refund {outstanding} more of {sku!r}")
        plan.append((purchased[sku], qty))
    return plan


def refund(store, order_id, items=None):
    """Refund part or all of an order.

    items: None to refund everything not yet refunded, or {sku: qty} for a partial refund.
    Refunded units go back into stock. Returns the Money refunded (goods plus their share of tax).
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    plan = _plan(store, order, items)
    rate = tax_rate(order.region)

    amount = total(li.unit_price * qty for li, qty in plan)
    # Tax is computed per line (goods amount x rate, rounded half-up to the cent), then summed.
    tax = total((li.unit_price * qty).times_rate(rate) for li, qty in plan)
    refund_total = amount + tax

    refunded = _refunded(order)
    for li, qty in plan:
        refunded[li.sku] = refunded.get(li.sku, 0) + qty
        store.restock(li.sku, qty)

    fully = all(refunded.get(li.sku, 0) >= li.qty for li in order.items)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        items={li.sku: qty for li, qty in plan},
        amount=refund_total.plain(),
        status=order.status,
    )
    return refund_total
