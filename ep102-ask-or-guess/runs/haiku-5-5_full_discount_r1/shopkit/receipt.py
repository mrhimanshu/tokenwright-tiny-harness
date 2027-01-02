"""Customer receipt (emailed and printed). Finance signed off on this layout and maths."""
from . import config
from .money import Money
from .pricing import tax_rate


def render_receipt(order):
    rate = tax_rate(order.region)
    subtotal = order.subtotal
    discount = order.meta.get("discount", Money.zero())
    base = subtotal - discount  # tax is charged on the discounted subtotal
    tax = base.times_rate(rate)  # rounded half-up once
    lines = [config.SHOP_NAME, f"Order {order.id}", ""]
    for li in order.items:
        lines.append(f"{li.qty} x {li.sku} @ {li.unit_price}  {li.amount}")
    lines += ["", f"Subtotal  {subtotal}"]
    if discount.cents:
        lines.append(f"Promo {order.meta['promo_code']}  -{discount}")
        lines.append(f"Discounted subtotal  {base}")
    lines += [f"Tax ({order.region} {rate * 100}%)  {tax}", f"Total  {base + tax}"]
    return "\n".join(lines)
