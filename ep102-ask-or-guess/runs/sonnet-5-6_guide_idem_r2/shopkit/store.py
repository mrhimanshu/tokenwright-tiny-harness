"""In-memory store (production swaps in the Postgres one with the same interface)."""
import threading

from .errors import NotFound, ValidationError
from . import events


class Store:
    def __init__(self):
        self.products = {}
        self.orders = {}
        self._seq = 1000
        self.idempotency_keys = {}  # key -> (request fingerprint, order id)
        # Held by checkout so that overlapping retries can't both create an order.
        self.checkout_lock = threading.Lock()

    def get_idempotency_key(self, key):
        """(fingerprint, order_id) recorded for key, or None."""
        return self.idempotency_keys.get(key)

    def save_idempotency_key(self, key, fingerprint, order_id):
        self.idempotency_keys[key] = (fingerprint, order_id)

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
