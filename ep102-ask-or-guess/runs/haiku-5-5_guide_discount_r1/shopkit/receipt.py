"""Customer receipt (emailed and printed). Finance signed off on this layout and maths."""
from . import config
from .pricing import tax_rate


def render_receipt(order):
    rate = tax_rate(order.region)
    subtotal = order.subtotal
    net = subtotal - order.discount  # tax is charged on the discounted price
    tax = net.times_rate(rate)  # tax on the net amount, rounded half-up once
    lines = [config.SHOP_NAME, f"Order {order.id}", ""]
    for li in order.items:
        lines.append(f"{li.qty} x {li.sku} @ {li.unit_price}  {li.amount}")
    lines += ["", f"Subtotal  {subtotal}"]
    if order.discount.cents:
        lines.append(f"Promo {order.discount_code}  -{order.discount}")
    lines += [f"Tax ({order.region} {rate * 100}%)  {tax}", f"Total  {net + tax}"]
    return "\n".join(lines)
