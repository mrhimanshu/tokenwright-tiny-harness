"""Customer receipt (emailed and printed). Finance signed off on this layout and maths."""
from . import config
from .pricing import tax_rate


def render_receipt(order):
    rate = tax_rate(order.region)
    subtotal = order.subtotal
    discount = order.meta.get("discount")
    taxable = subtotal if discount is None else subtotal - discount
    tax = taxable.times_rate(rate)  # tax on the discounted subtotal, rounded half-up once
    lines = [config.SHOP_NAME, f"Order {order.id}", ""]
    for li in order.items:
        lines.append(f"{li.qty} x {li.sku} @ {li.unit_price}  {li.amount}")
    lines += ["", f"Subtotal  {subtotal}"]
    if discount is not None:
        lines.append(f"Discount ({order.meta['promo_code']})  -{discount}")
    lines += [f"Tax ({order.region} {rate * 100}%)  {tax}", f"Total  {taxable + tax}"]
    return "\n".join(lines)
