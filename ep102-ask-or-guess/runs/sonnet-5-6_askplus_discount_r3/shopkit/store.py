"""In-memory store (production swaps in the Postgres one with the same interface)."""
from .errors import NotFound, ValidationError
from . import events


class Store:
    def __init__(self):
        self.products = {}
        self.orders = {}
        self._seq = 1000

    def add_product(self, product):
        self.products[product.sku] = product

    def get_product(self, sku):
        try:
            return self.products[sku]
        except KeyError:
            raise NotFound(f"no product {sku!r}")

    def get_order(self, order_id):
        try:
            return self.orders[order_id]
        except KeyError:
            raise NotFound(f"no order {order_id!r}")

    def has_ordered(self, customer_id):
        """True if the customer has an order that wasn't cancelled."""
        return any(o.customer_id == customer_id and o.status != "cancelled" for o in self.orders.values())

    def next_order_id(self):
        self._seq += 1
        return f"A{self._seq}"

    def save_order(self, order):
        self.orders[order.id] = order

    def restock(self, sku, qty):
        if qty <= 0:
            raise ValidationError("restock quantity must be positive")
        p = self.get_product(sku)
        p.stock += qty
        events.emit("stock.restocked", sku=sku, qty=qty, stock=p.stock)
