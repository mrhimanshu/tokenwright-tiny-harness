# DEPRECATED flat-rate fees (2024)
def shipping_fee(order_cents, region, express=False):
    return 899 if express else 499
