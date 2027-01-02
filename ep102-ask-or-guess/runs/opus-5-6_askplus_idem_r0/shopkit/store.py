"""In-memory store (production swaps in the Postgres one with the same interface)."""
import threading

from .errors import NotFound, ValidationError
from . import events


class Store:
    def __init__(self):
        self.products = {}
        self.orders = {}
        self._seq = 1000
        self._order_ids_by_key = {}  # (customer_id, idempotency_key) -> order id
        self._idempotency_lock = threading.Lock()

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
        if order.idempotency_key:
            self._order_ids_by_key[(order.customer_id, order.idempotency_key)] = order.id

    def find_order_by_key(self, customer_id, idempotency_key):
        """The order this customer already placed with this key, or None."""
        order_id = self._order_ids_by_key.get((customer_id, idempotency_key))
        return None if order_id is None else self.orders[order_id]

    def idempotency_lock(self, customer_id, idempotency_key):
        """Context manager: only one checkout per (customer, key) runs at a time.

        One lock for all keys is enough in memory; a database store can lock per key.
        """
        return self._idempotency_lock

    def restock(self, sku, qty):
        if qty <= 0:
            raise ValidationError("restock quantity must be positive")
        p = self.get_product(sku)
        p.stock += qty
        events.emit("stock.restocked", sku=sku, qty=qty, stock=p.stock)
