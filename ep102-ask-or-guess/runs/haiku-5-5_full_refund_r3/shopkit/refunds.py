"""Refunds: full or partial, for an existing order. Called by support tooling."""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate

REFUNDED_KEY = "refunded_qty"  # {sku: units refunded so far}, kept in order.meta
REFUNDED_AMOUNT_KEY = "refunded_cents"  # money refunded so far, kept in order.meta


def _refunded_so_far(order):
    return dict(order.meta.get(REFUNDED_KEY, {}))


def refund(store, order_id, items=None):
    """Refund an order.

    items=None refunds every unit still refundable and returns the amount refunded.
    items={sku: qty} refunds part of the order and returns the goods amount plus
    their share of tax (goods x the order region's rate, rounded half-up).
    Refunded units go back into stock.
    """
    order = store.get_order(order_id)
    bought = {}
    for li in order.items:
        bought[li.sku] = bought.get(li.sku, 0) + li.qty
    already = _refunded_so_far(order)
    remaining = {sku: bought[sku] - already.get(sku, 0) for sku in bought}

    if items is None:
        request = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not request:
            raise ValidationError(f"order {order_id} has nothing left to refund")
    else:
        if not items:
            raise ValidationError("nothing to refund")
        request = {}
        for sku, qty in items.items():
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if sku not in bought:
                raise ValidationError(f"{sku!r} is not on order {order_id}")
            if qty > remaining[sku]:
                raise ValidationError(
                    f"only {remaining[sku]} of {sku!r} left to refund on order {order_id}"
                )
            request[sku] = qty

    # Validation is done; from here on nothing can fail, so the order is never half-refunded.
    unit_price = {li.sku: li.unit_price for li in order.items}
    rate = tax_rate(order.region)
    refunded_amount = Money(order.meta.get(REFUNDED_AMOUNT_KEY, 0))
    fully_refunded = all(already.get(sku, 0) + request.get(sku, 0) == n for sku, n in bought.items())
    if items is None and fully_refunded:
        # Everything left goes back: that is exactly the order total minus what was already refunded.
        # (Per-unit tax below can differ from order.tax by a cent because compute_totals rounds per line.)
        refund_total = order.total - refunded_amount
    else:
        goods = Money.zero()
        tax = Money.zero()
        for sku, qty in request.items():
            amount = unit_price[sku] * qty
            goods = goods + amount
            tax = tax + amount.times_rate(rate)
        refund_total = goods + tax

    for sku, qty in request.items():
        store.restock(sku, qty)
        already[sku] = already.get(sku, 0) + qty
    order.meta[REFUNDED_KEY] = already
    order.meta[REFUNDED_AMOUNT_KEY] = (refunded_amount + refund_total).cents

    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        amount=refund_total.plain(),
        items={sku: qty for sku, qty in request.items()},
        status=order.status,
    )
    return refund_total
