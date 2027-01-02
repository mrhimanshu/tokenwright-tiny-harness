"""In-memory store (production swaps in the Postgres one with the same interface)."""
from .errors import NotFound, ValidationError
from . import events


class Store:
    def __init__(self):
        self.products = {}
        self.orders = {}
        self._idempotency = {}  # (customer_id, key) -> {"cart", "region", "order_id"}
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

    def get_idempotency_record(self, customer_id, key):
        return self._idempotency.get((customer_id, key))

    def save_idempotency_record(self, customer_id, key, cart, region, order_id):
        self._idempotency[(customer_id, key)] = {
            "cart": dict(cart),
            "region": region,
            "order_id": order_id,
        }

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
