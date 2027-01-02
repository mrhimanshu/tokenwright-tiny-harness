"""Customer receipt (emailed and printed). Finance signed off on this layout and maths."""
from . import config
from .pricing import tax_rate


def render_receipt(order):
    rate = tax_rate(order.region)
    subtotal = order.subtotal
    discount = order.discount
    taxable = subtotal - discount  # promo discount comes off before tax
    tax = taxable.times_rate(rate)  # tax on the taxable amount, rounded half-up once
    lines = [config.SHOP_NAME, f"Order {order.id}", ""]
    for li in order.items:
        lines.append(f"{li.qty} x {li.sku} @ {li.unit_price}  {li.amount}")
    lines += ["", f"Subtotal  {subtotal}"]
    if discount.cents:
        lines.append(f"Promo {order.meta.get('promo_code', '')}  -{discount}")
    lines += [f"Tax ({order.region} {rate * 100}%)  {tax}", f"Total  {taxable + tax}"]
    return "\n".join(lines)
