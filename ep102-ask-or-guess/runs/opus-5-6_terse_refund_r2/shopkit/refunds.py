from . import events
from .errors import ValidationError
from .money import Money, total


def refund(store, order_id, items=None):
    """Refund an order and return the Money refunded, tax included.

    items is {sku: qty}; None refunds everything not refunded yet. Can be called
    repeatedly for partial refunds. Does not restock: call store.restock() if the
    goods come back.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")

    history = order.meta.get("refunds", [])
    lines = {li.sku: li for li in order.items}
    remaining = {
        sku: li.qty - sum(r["items"].get(sku, 0) for r in history)
        for sku, li in lines.items()
    }
    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    else:
        _check_items(items, remaining, order_id)

    subtotal = total(lines[sku].unit_price * qty for sku, qty in items.items())
    # Share out the tax actually charged on a running total, so that the refunds
    # of a fully refunded order add up to exactly order.total.
    refunded_subtotal = Money(sum(r["subtotal_cents"] for r in history)) + subtotal
    refunded_tax = Money(sum(r["tax_cents"] for r in history))
    tax = _tax_share(order, refunded_subtotal) - refunded_tax
    amount = subtotal + tax

    record = {"items": dict(items), "subtotal_cents": subtotal.cents, "tax_cents": tax.cents}
    order.meta["refunds"] = [*history, record]
    fully_refunded = all(qty == items.get(sku, 0) for sku, qty in remaining.items())
    if fully_refunded:
        order.status = "refunded"
    store.save_order(order)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(items),
        amount=amount.plain(),
        fully_refunded=fully_refunded,
    )
    return amount


def _check_items(items, remaining, order_id):
    if not isinstance(items, dict) or not items:
        raise ValidationError("items must be a non-empty {sku: qty}")
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not in order {order_id!r}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")


def _tax_share(order, subtotal):
    """order.tax in proportion to subtotal, rounded half-up to the cent."""
    whole = order.subtotal.cents
    if whole == 0:
        return Money.zero()
    return Money((2 * order.tax.cents * subtotal.cents + whole) // (2 * whole))
