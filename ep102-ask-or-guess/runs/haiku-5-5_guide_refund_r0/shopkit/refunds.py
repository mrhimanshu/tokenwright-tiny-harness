"""Refunds: full or partial, tax-inclusive, restocks the returned units.

Refunded quantities per sku are tracked in order.meta["refunded_qty"] and each
refund is appended to order.meta["refunds"].

Tax: each refund is priced with the same per-line tax rule checkout used. The
amount for a sku is gross(cumulative refunded qty) - gross(previously refunded
qty), so the sum of all refunds for an order equals order.total exactly, even
when a line is refunded in several steps.
"""
from . import events
from .errors import ValidationError
from .models import LineItem
from .money import Money
from .pricing import compute_totals

REFUNDABLE_STATUSES = ("placed", "partially_refunded")


def _gross_cents(order, sku, unit_price, qty):
    """Tax-inclusive cents for `qty` units of one order line."""
    _, _, tot = compute_totals([LineItem(sku, qty, unit_price)], order.region)
    return tot.cents


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still unrefunded if items is None.

    Returns the refunded Money amount (tax included). Raises ValidationError for
    bad input and NotFound for unknown orders. Nothing is changed unless the
    whole refund is valid.
    """
    order = store.get_order(order_id)
    if order.status not in REFUNDABLE_STATUSES:
        raise ValidationError(f"order {order_id!r} is {order.status!r}, can't refund it")

    by_sku = {li.sku: li for li in order.items}
    refunded = dict(order.meta.get("refunded_qty", {}))  # written back only once the refund is valid

    if items is None:
        request = {sku: li.qty - refunded.get(sku, 0) for sku, li in by_sku.items()}
        request = {sku: qty for sku, qty in request.items() if qty > 0}
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} dict")
        request = dict(items)

    if not request:
        raise ValidationError(f"nothing left to refund on order {order_id!r}")

    plan = []  # (sku, qty, cents)
    for sku, qty in request.items():
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad refund quantity for {sku!r}")
        li = by_sku.get(sku)
        if li is None:
            raise ValidationError(f"{sku!r} isn't on order {order_id!r}")
        store.get_product(sku)  # make sure restock can't fail halfway through
        before = refunded.get(sku, 0)
        if before + qty > li.qty:
            raise ValidationError(f"only {li.qty - before} of {sku!r} left to refund")
        cents = (_gross_cents(order, sku, li.unit_price, before + qty)
                 - _gross_cents(order, sku, li.unit_price, before))
        plan.append((sku, qty, cents))

    # Validation done; apply.
    for sku, qty, _ in plan:
        store.restock(sku, qty)
        refunded[sku] = refunded.get(sku, 0) + qty

    amount = Money(sum(cents for _, _, cents in plan))
    fully = all(refunded.get(sku, 0) == li.qty for sku, li in by_sku.items())
    order.meta["refunded_qty"] = refunded
    order.status = "refunded" if fully else "partially_refunded"
    order.meta.setdefault("refunds", []).append({"amount": amount.plain(), "items": dict(request)})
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
