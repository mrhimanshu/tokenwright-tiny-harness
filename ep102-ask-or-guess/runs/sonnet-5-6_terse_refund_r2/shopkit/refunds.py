"""Refunds requested through support.

Records the refund and announces it. Does not move money or put stock back.
"""
from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund {sku: qty} from an order, or everything not yet refunded if items is None.

    Returns the Money to give back, including tax. Tax is the matching share of the
    tax stored on the order, so refunding every item adds up to exactly order.total.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    remaining, prices = {}, {}
    for li in order.items:
        remaining[li.sku] = remaining.get(li.sku, 0) + li.qty
        prices[li.sku] = li.unit_price  # price paid, not today's price
    done = order.meta.get("refunds", [])
    for r in done:
        for sku, qty in r["items"].items():
            remaining[sku] -= qty

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    elif not items:
        raise ValidationError("nothing to refund")

    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")

    before = total(r["subtotal"] for r in done)
    subtotal = total(prices[sku] * qty for sku, qty in items.items())
    # Difference of running totals, so rounding never drifts across partial refunds.
    tax = _tax_share(order, before + subtotal) - _tax_share(order, before)
    amount = subtotal + tax

    order.meta["refunds"] = done + [
        {"items": dict(items), "subtotal": subtotal, "tax": tax, "amount": amount}
    ]
    full = all(qty == items.get(sku, 0) for sku, qty in remaining.items())
    order.status = "refunded" if full else "partially_refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        amount=amount.plain(),
        tax=tax.plain(),
        full=full,
    )
    return amount


def _tax_share(order, subtotal):
    """Tax belonging to `subtotal` worth of the order, rounded half-up."""
    whole = order.subtotal.cents
    if not whole:
        return Money.zero()
    return Money((2 * order.tax.cents * subtotal.cents + whole) // (2 * whole))
