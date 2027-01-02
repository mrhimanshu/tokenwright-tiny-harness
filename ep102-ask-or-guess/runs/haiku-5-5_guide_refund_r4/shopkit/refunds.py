"""Refunds: full or partial, tax-inclusive, restocks returned units.

An order keeps a running count of refunded units per SKU in meta["refunded_qty"].
Status moves placed -> partially_refunded -> refunded.

Tax: Order only stores the aggregate tax, so each line's share of it is derived
from the stored values (proportional to line amount, largest-remainder rounding).
Per-line shares sum exactly to order.tax, and refunding every unit returns exactly
order.total. Partial refunds use cumulative floor division, so repeated partial
refunds also add up to the exact line share with no drift.
"""
from . import events
from .errors import ValidationError
from .money import Money


def _line_tax_shares(order):
    """Integer cents of tax attributable to each item in order.items (same order)."""
    items = order.items
    subtotal = order.subtotal.cents
    tax = order.tax.cents
    if subtotal == 0 or not items:
        return [0] * len(items)
    numerators = [tax * li.amount.cents for li in items]
    shares = [n // subtotal for n in numerators]
    leftover = tax - sum(shares)  # always 0 <= leftover < len(items)
    by_remainder = sorted(range(len(items)), key=lambda i: (-(numerators[i] % subtotal), i))
    for i in by_remainder[:leftover]:
        shares[i] += 1
    return shares


def _cum_tax(share, qty, k):
    """Tax cents owed for the first k of qty units on a line with total tax `share`."""
    return share * k // qty


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still unrefunded if None.

    Returns the refunded amount as Money, tax included. Validates the whole request
    before changing anything.
    """
    order = store.get_order(order_id)
    if order.status in ("cancelled", "refunded"):
        raise ValidationError(f"order {order_id!r} is {order.status}, nothing to refund")

    refunded = order.meta.setdefault("refunded_qty", {})
    by_sku = {li.sku: li for li in order.items}
    if items is None:
        request = {li.sku: li.qty - refunded.get(li.sku, 0) for li in order.items}
        request = {sku: q for sku, q in request.items() if q > 0}
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} mapping")
        request = {}
        for sku, qty in items.items():
            if sku not in by_sku:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            left = by_sku[sku].qty - refunded.get(sku, 0)
            if qty > left:
                raise ValidationError(f"can only refund {left} more of {sku!r}")
            request[sku] = qty
    if not request:
        raise ValidationError(f"nothing left to refund on order {order_id!r}")

    # Compute every amount before mutating anything.
    shares = dict(zip((li.sku for li in order.items), _line_tax_shares(order)))
    amount = Money.zero()
    for sku, qty in request.items():
        li = by_sku[sku]
        already = refunded.get(sku, 0)
        tax_part = _cum_tax(shares[sku], li.qty, already + qty) - _cum_tax(shares[sku], li.qty, already)
        amount = amount + li.unit_price * qty + Money(tax_part)

    # Apply: counts, stock, status, then events.
    for sku, qty in request.items():
        refunded[sku] = refunded.get(sku, 0) + qty
    for sku, qty in request.items():
        store.restock(sku, qty)

    fully = all(refunded.get(li.sku, 0) == li.qty for li in order.items)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        amount=amount.plain(),
        items=dict(request),
        status=order.status,
    )
    return amount
