"""Full and partial order refunds."""
from datetime import datetime, timezone

from . import events
from .errors import ValidationError
from .models import Refund
from .money import Money, total
from .pricing import tax_rate


def refund(store, order_id, items=None, now=None):
    """Refund items {sku: qty} of an order, or everything not yet refunded if items is None.

    Refunded units go back into stock. A partial refund returns the goods plus tax on them
    at the region's rate. The refund that completes an order returns whatever is left of
    what was charged, so the refunds always add up to exactly order.total.
    """
    order = store.get_order(order_id)
    if order.status == "cancelled":
        raise ValidationError(f"order {order_id!r} is cancelled")
    history = order.meta.get("refunds", [])

    remaining, prices = {}, {}
    for li in order.items:
        remaining[li.sku] = remaining.get(li.sku, 0) + li.qty
        prices[li.sku] = li.unit_price
    for past in history:
        for sku, qty in past.items.items():
            remaining[sku] -= qty

    if items is None:
        items = {sku: qty for sku, qty in remaining.items() if qty}
        if not items:
            raise ValidationError(f"order {order_id!r} is already fully refunded")
    if not items:
        raise ValidationError("nothing to refund")

    # Check every line before changing anything, so a bad request has no effect.
    for sku, qty in items.items():
        if sku not in remaining:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"bad quantity for {sku!r}")
        if qty > remaining[sku]:
            raise ValidationError(f"only {remaining[sku]} of {sku!r} left to refund")
        store.get_product(sku)

    subtotal = total(prices[sku] * qty for sku, qty in items.items())
    tax_left = order.tax - total(r.tax for r in history)
    completes = sum(items.values()) == sum(remaining.values())
    if completes:
        tax = tax_left
    else:
        tax = min(subtotal.times_rate(tax_rate(order.region)), tax_left)

    result = Refund(order.id, dict(items), now or datetime.now(timezone.utc), subtotal, tax, subtotal + tax)
    order.meta["refunds"] = history + [result]
    order.status = "refunded" if completes else "partially_refunded"
    store.save_order(order)
    for sku, qty in result.items.items():
        store.restock(sku, qty)
    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items=dict(result.items),
        total=result.total.plain(),
    )
    return result
