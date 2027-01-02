"""Customer receipt (emailed and printed). Finance signed off on this layout and maths."""
from . import config
from .pricing import tax_rate


def render_receipt(order):
    rate = tax_rate(order.region)
    lines = [config.SHOP_NAME, f"Order {order.id}", ""]
    for li in order.items:
        lines.append(f"{li.qty} x {li.sku} @ {li.unit_price}  {li.amount}")
    lines += ["", f"Subtotal  {order.subtotal}"]
    if order.promo_code:
        lines.append(f"Discount ({order.promo_code})  -{order.discount}")
    # Show what was charged; don't recalculate it here.
    lines += [f"Tax ({order.region} {rate * 100}%)  {order.tax}", f"Total  {order.total}"]
    return "\n".join(lines)
