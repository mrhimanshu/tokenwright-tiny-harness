"""Customer receipt (emailed and printed). Finance signed off on this layout and maths."""
from . import config
from .pricing import tax_rate


def render_receipt(order):
    rate = tax_rate(order.region)
    subtotal = order.subtotal
    tax = subtotal.times_rate(rate)  # tax on the subtotal, rounded half-up once
    lines = [config.SHOP_NAME, f"Order {order.id}", ""]
    for li in order.items:
        lines.append(f"{li.qty} x {li.sku} @ {li.unit_price}  {li.amount}")
    lines += ["", f"Subtotal  {subtotal}", f"Tax ({order.region} {rate * 100}%)  {tax}", f"Total  {subtotal + tax}"]
    return "\n".join(lines)
