"""In-memory store (production swaps in the Postgres one with the same interface)."""
import threading

from .errors import NotFound, ValidationError
from . import events


class Store:
    def __init__(self):
        self.products = {}
        self.orders = {}
        self.idempotency = {}  # key -> (request fingerprint, order_id)
        self._seq = 1000
        # Serialises place_order so two retries with the same key can't both create an order.
        # Postgres store: use a unique constraint on the key instead.
        self.order_lock = threading.RLock()

    def get_idempotent(self, key):
        return self.idempotency.get(key)

    def save_idempotent(self, key, fingerprint, order_id):
        self.idempotency[key] = (fingerprint, order_id)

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
