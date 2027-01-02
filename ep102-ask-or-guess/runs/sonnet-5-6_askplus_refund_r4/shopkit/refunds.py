"""Refunds for support. Records the refund and emits events; it does not move money itself."""
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None, *, idempotency_key=None, now=None):
    """Refund {sku: qty} from an order and return the refunded Money.

    items=None refunds everything not yet refunded. A refund that leaves units
    outstanding returns goods plus tax on them (rounded half-up once). The one that
    refunds the last units returns the rest of order.total, so that the refunds
    always add up to exactly what was charged.

    Repeating a call with the same idempotency_key returns the original amount
    without refunding again.
    """
    order = store.get_order(order_id)
    if items is not None:
        _check_items(items)
    history = order.meta.get("refunds", [])

    if idempotency_key is not None:
        for past in history:
            if past["idempotency_key"] == idempotency_key:
                if items != past["requested"]:
                    raise ValidationError("idempotency key was already used for a different refund")
                return past["amount"]

    if order.status == "cancelled":
        raise ValidationError(f"order {order_id} is cancelled")

    remaining = {li.sku: li.qty for li in order.items}
    for past in history:
        for sku, qty in past["items"].items():
            remaining[sku] -= qty

    if items is None:
        refunding = {sku: qty for sku, qty in remaining.items() if qty}
        if not refunding:
            raise ValidationError(f"order {order_id} is already fully refunded")
    else:
        refunding = dict(items)
        for sku, qty in refunding.items():
            if qty > remaining.get(sku, 0):
                raise ValidationError(f"only {remaining.get(sku, 0)} of {sku!r} left to refund")

    # Look everything up before changing anything, so a failure leaves no half refund.
    for sku in refunding:
        store.get_product(sku)

    outstanding = order.total - total(past["amount"] for past in history)
    is_last = all(refunding.get(sku, 0) == qty for sku, qty in remaining.items())
    if is_last:
        amount = outstanding
    else:
        goods = total(li.unit_price * refunding.get(li.sku, 0) for li in order.items)
        amount = min(goods + goods.times_rate(tax_rate(order.region)), outstanding)

    order.meta["refunds"] = history + [{
        "items": refunding,
        "requested": None if items is None else dict(items),
        "amount": amount,
        "at": now or datetime.now(timezone.utc),
        "idempotency_key": idempotency_key,
    }]
    order.status = "refunded" if is_last else "partially_refunded"
    store.save_order(order)
    for sku, qty in refunding.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(refunding),
        amount=amount.plain(),
    )
    return amount


def _check_items(items):
    if not isinstance(items, dict) or not items:
        raise ValidationError("items must be a non-empty {sku: qty} dict")
    for sku, qty in items.items():
        if type(qty) is not int or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
