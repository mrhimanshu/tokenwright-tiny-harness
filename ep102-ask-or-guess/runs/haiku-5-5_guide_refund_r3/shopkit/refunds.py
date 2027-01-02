"""Refunds: full or partial, for placed orders. Amounts are what the customer paid, tax included."""
from . import events
from .errors import ValidationError
from .money import Money
from .pricing import compute_totals

REFUNDS_KEY = "refunds"  # order.meta key holding the list of refund records
REFUNDABLE = ("placed", "partially_refunded")


def _records(order):
    return order.meta.get(REFUNDS_KEY, [])


def _refunded(order, sku):
    """(qty, tax cents) already refunded for one sku on this order."""
    qty = tax = 0
    for r in _records(order):
        if r["sku"] == sku:
            qty += r["qty"]
            tax += r["tax_cents"]
    return qty, tax


def _half_up_div(a, b):
    """round(a / b) half-up for non-negative ints, exact."""
    return (2 * a + b) // (2 * b)


def refund(store, order_id, items=None):
    """Refund `items` ({sku: qty}) from an order, or everything still unrefunded if items is None.

    Refunded units go back into stock. Emits stock.restocked (per sku, via store.restock)
    and one order.refunded event. Returns the refunded amount as Money (tax included).
    """
    order = store.get_order(order_id)
    if order.status not in REFUNDABLE:
        raise ValidationError(f"order {order_id!r} is {order.status}, can't refund it")

    lines = {li.sku: li for li in order.items}

    if items is None:
        request = {}
        for sku, li in lines.items():
            left = li.qty - _refunded(order, sku)[0]
            if left > 0:
                request[sku] = left
        if not request:
            raise ValidationError(f"order {order_id!r} has nothing left to refund")
    else:
        if not isinstance(items, dict) or not items:
            raise ValidationError("items must be a non-empty {sku: qty} dict")
        request = items

    # Validate everything before changing any state.
    plan = []
    for sku, qty in request.items():
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValidationError(f"bad refund quantity for {sku!r}")
        li = lines.get(sku)
        if li is None:
            raise ValidationError(f"{sku!r} is not on order {order_id!r}")
        done_qty, done_tax = _refunded(order, sku)
        left = li.qty - done_qty
        if qty > left:
            raise ValidationError(f"only {left} of {sku!r} left to refund on {order_id!r}")
        store.get_product(sku)  # fail before touching anything if the product is gone

        _, line_tax, _ = compute_totals([li], order.region)
        if qty == left:
            # Last units of this line: take whatever tax is left so rounding never drifts.
            tax = line_tax.cents - done_tax
        else:
            tax = _half_up_div(line_tax.cents * qty, li.qty)
        amount = li.unit_price * qty + Money(tax)
        plan.append((sku, qty, tax, amount))

    refund_total = Money.zero()
    records = order.meta.setdefault(REFUNDS_KEY, [])
    for sku, qty, tax, amount in plan:
        store.restock(sku, qty)  # emits stock.restocked
        records.append({"sku": sku, "qty": qty, "tax_cents": tax, "amount_cents": amount.cents})
        refund_total = refund_total + amount

    fully = all(_refunded(order, li.sku)[0] == li.qty for li in order.items)
    order.status = "refunded" if fully else "partially_refunded"
    store.save_order(order)

    events.emit(
        "order.refunded",
        order_id=order.id,
        customer_id=order.customer_id,
        items={sku: qty for sku, qty, _, _ in plan},
        amount=refund_total.plain(),
        status=order.status,
    )
    return refund_total
