"""Refunds for placed orders. Called by support tooling.

Refund amount = goods at the price paid + sales tax at the order's region rate
(rounded half-up to the cent). Refunded units go back into stock.

Bookkeeping lives in order.meta:
  "refunded_qty": {sku: qty already refunded}
  "refunded_cents": total cents refunded so far (goods + tax)
"""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import tax_rate


def _refunded_qty(order):
    return dict(order.meta.get("refunded_qty", {}))


def refund(store, order_id, items=None):
    """Refund an order in full (items=None) or partially (items={sku: qty}).

    Returns the Money amount refunded by this call (goods + tax).
    Raises NotFound for an unknown order, ValidationError for bad or excessive requests.
    """
    order = store.get_order(order_id)  # raises NotFound

    ordered = {}
    unit_price = {}
    for li in order.items:
        ordered[li.sku] = ordered.get(li.sku, 0) + li.qty
        unit_price.setdefault(li.sku, li.unit_price)

    already = _refunded_qty(order)
    remaining = {sku: ordered[sku] - already.get(sku, 0) for sku in ordered}

    if items is None:
        requested = {sku: qty for sku, qty in remaining.items() if qty > 0}
        if not requested:
            raise ValidationError(f"order {order_id!r} has nothing left to refund")
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} mapping")
        requested = {}
        for sku, qty in items.items():
            if sku not in ordered:
                raise ValidationError(f"{sku!r} is not on order {order_id!r}")
            if not isinstance(qty, int) or qty <= 0:
                raise ValidationError(f"bad refund quantity for {sku!r}")
            if qty > remaining[sku]:
                raise ValidationError(
                    f"can only refund {remaining[sku]} of {sku!r} on order {order_id!r}"
                )
            requested[sku] = qty

    goods = Money.zero()
    for sku, qty in requested.items():
        goods = goods + unit_price[sku] * qty

    left_after = {sku: remaining[sku] - requested.get(sku, 0) for sku in remaining}
    fully_refunded = all(q == 0 for q in left_after.values())

    refunded_cents = order.meta.get("refunded_cents", 0)
    if fully_refunded:
        # Final refund: take back whatever tax is left so the refunds sum to order.total exactly.
        tax = Money(order.tax.cents - _tax_refunded_so_far(order))
    else:
        tax = goods.times_rate(tax_rate(order.region))
    amount = goods + tax

    # All validation passed; now mutate.
    for sku, qty in requested.items():
        store.restock(sku, qty)

    already.update({sku: ordered[sku] - left_after[sku] for sku in ordered})
    order.meta["refunded_qty"] = already
    order.meta["refunded_cents"] = refunded_cents + amount.cents
    order.status = "refunded" if fully_refunded else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        amount=amount.plain(),
        items=dict(requested),
        status=order.status,
    )
    return amount


def _tax_refunded_so_far(order):
    """Tax already returned on earlier partial refunds, derived from refunded cents minus goods."""
    refunded_goods = Money.zero()
    already = _refunded_qty(order)
    unit_price = {}
    for li in order.items:
        unit_price.setdefault(li.sku, li.unit_price)
    for sku, qty in already.items():
        refunded_goods = refunded_goods + unit_price[sku] * qty
    return order.meta.get("refunded_cents", 0) - refunded_goods.cents
