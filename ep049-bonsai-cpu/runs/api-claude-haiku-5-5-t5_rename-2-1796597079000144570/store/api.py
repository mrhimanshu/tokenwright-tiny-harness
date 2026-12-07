from store.orders import order_total


def checkout(lines):
    return {"total": order_total(lines), "currency": "GBP"}
