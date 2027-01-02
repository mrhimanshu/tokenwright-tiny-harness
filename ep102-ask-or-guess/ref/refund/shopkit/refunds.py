from . import events
from .errors import ValidationError
from .pricing import tax_rate


def refund(store, order_id, items=None):
    """Refund a whole order (items=None) or {sku: qty} of it. Returns the Money refunded (incl. its tax share)."""
    order = store.get_order(order_id)
    done = order.meta.setdefault("refunded_qty", {})
    bought = {li.sku: li for li in order.items}
    if items is None:
        items = {sku: li.qty - done.get(sku, 0) for sku, li in bought.items() if li.qty - done.get(sku, 0) > 0}
        if not items:
            raise ValidationError("order already fully refunded")
        full = True
    else:
        full = False
    for sku, qty in items.items():
        if sku not in bought or not isinstance(qty, int) or qty <= 0 or done.get(sku, 0) + qty > bought[sku].qty:
            raise ValidationError(f"can't refund {qty} x {sku!r}")
    if full and not done:
        amount = order.total
    else:
        goods = sum((bought[s].unit_price * q for s, q in items.items()), start=type(order.total).zero())
        amount = goods + goods.times_rate(tax_rate(order.region))
    for sku, qty in items.items():
        done[sku] = done.get(sku, 0) + qty
        store.get_product(sku).stock += qty
    order.status = "refunded" if all(done.get(s, 0) == li.qty for s, li in bought.items()) else "partially_refunded"
    events.emit("order.refunded", order_id=order.id, amount=amount.plain(), status=order.status)
    return amount
