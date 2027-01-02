"""Refunds: full or partial, for support. Refunded units go back into stock."""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate

QTY_KEY = "refunded_qty"  # {sku: qty} kept in order.meta
TAX_KEY = "refunded_tax_cents"  # running total of tax refunded so far


def refund(store, order_id, items=None):
    """Refund an order, or part of it.

    items=None refunds everything not yet refunded. Otherwise items is {sku: qty}.
    Returns (goods, tax, total) as Money for what this call refunded.
    """
    order = store.get_order(order_id)
    done = order.meta.setdefault(QTY_KEY, {})
    lines = {li.sku: li for li in order.items}
    remaining = {sku: li.qty - done.get(sku, 0) for sku, li in lines.items()}

    if items is None:
        request = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not request:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    else:
        if not items:
            raise ValidationError("nothing to refund")
        request = {}
        for sku, qty in items.items():
            if sku not in lines:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > remaining[sku]:
                raise ValidationError(
                    f"only {remaining[sku]} of {sku!r} left to refund on {order_id!r}"
                )
            request[sku] = qty

    # Everything is validated; from here on we mutate.
    goods = Money.zero()
    for sku, qty in request.items():
        goods = goods + lines[sku].unit_price * qty

    left_after = sum(remaining.values()) - sum(request.values())
    if left_after == 0:
        # Final refund: give back whatever tax is still outstanding so the
        # refunds add up exactly to what was charged.
        tax = order.tax - Money(order.meta.get(TAX_KEY, 0))
    else:
        tax = goods.times_rate(tax_rate(order.region))
    total = goods + tax

    for sku, qty in request.items():
        done[sku] = done.get(sku, 0) + qty
        store.restock(sku, qty)
    order.meta[TAX_KEY] = order.meta.get(TAX_KEY, 0) + tax.cents
    order.status = "refunded" if left_after == 0 else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order_id,
        items=dict(request),
        total=total.plain(),
        status=order.status,
    )
    return goods, tax, total
