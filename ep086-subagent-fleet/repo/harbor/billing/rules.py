EXPRESS_MULTIPLIER = 1.75
SMALL_ORDER_LIMIT = 2500      # orders below this pay the small-order fee


def small_order_fee(order_cents):
    return 199 if order_cents < SMALL_ORDER_LIMIT else 0
