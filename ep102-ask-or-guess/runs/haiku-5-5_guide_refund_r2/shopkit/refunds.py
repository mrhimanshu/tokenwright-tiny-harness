"""Refunds: full or partial, returning stock and emitting order.refunded."""
from . import events
from .errors import ValidationError
from .money import Money


def _tax_shares(order):
    """Split order.tax across the lines in proportion to line amount.

    The shares always sum to exactly order.tax (largest-remainder allocation), so
    refunds add up to what the customer actually paid, whatever the current tax rates are.
    """
    amounts = [li.amount.cents for li in order.items]
    subtotal = sum(amounts)
    tax = order.tax.cents
    if subtotal == 0:
        return [0] * len(amounts)
    shares = [tax * a // subtotal for a in amounts]
    leftover = tax - sum(shares)
    by_remainder = sorted(range(len(amounts)), key=lambda i: (-(tax * amounts[i] % subtotal), i))
    for i in by_remainder[:leftover]:
        shares[i] += 1
    return shares


def _paid_for_qty(paid_cents, qty_total, qty_so_far):
    """Cents the customer has paid for the first `qty_so_far` of a line's `qty_total` units.

    Rounded half-up, so refunding the whole line returns exactly paid_cents.
    """
    return (2 * paid_cents * qty_so_far + qty_total) // (2 * qty_total)


def refund(store, order_id, items=None):
    """Refund some or all of an order.

    items: {sku: qty} for a partial refund, or None to refund everything not yet refunded.
    Returns the refunded amount as Money (tax included).
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order.id} was cancelled, nothing to refund")

    already = dict(order.meta.get("refunded_qty", {}))
    remaining = {li.sku: li.qty - already.get(li.sku, 0) for li in order.items}
    if items is None:
        request = {sku: n for sku, n in remaining.items() if n > 0}
        if not request:
            raise ValidationError(f"order {order.id} is already fully refunded")
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} dict")
        request = {}
        for sku, qty in items.items():
            if sku not in remaining:
                raise ValidationError(f"{sku!r} is not on order {order.id}")
            if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                raise ValidationError(f"bad quantity for {sku!r}")
            if qty > remaining[sku]:
                raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
            request[sku] = qty

    # Check every product exists before touching stock, so we don't half-refund.
    for sku in request:
        store.get_product(sku)

    shares = _tax_shares(order)
    refund_cents = 0
    new_refunded = dict(already)
    for i, li in enumerate(order.items):
        qty = request.get(li.sku, 0)
        if not qty:
            continue
        paid = li.amount.cents + shares[i]
        before = already.get(li.sku, 0)
        after = before + qty
        refund_cents += _paid_for_qty(paid, li.qty, after) - _paid_for_qty(paid, li.qty, before)
        new_refunded[li.sku] = after

    for sku, qty in request.items():
        store.restock(sku, qty)  # emits stock.restocked for the warehouse

    order.meta["refunded_qty"] = new_refunded
    fully = all(new_refunded.get(li.sku, 0) == li.qty for li in order.items)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    amount = Money(refund_cents)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(request),
        status=order.status,
    )
    return amount
