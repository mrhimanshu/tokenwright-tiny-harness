"""In-memory store (production swaps in the Postgres one with the same interface)."""
from .errors import NotFound, ValidationError
from . import events


class Store:
    def __init__(self):
        self.products = {}
        self.orders = {}
        self.order_ids_by_key = {}  # Idempotency-Key -> order id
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

    def next_order_id(self):
        self._seq += 1
        return f"A{self._seq}"

    def save_order(self, order, idempotency_key=None):
        self.orders[order.id] = order
        if idempotency_key is not None:
            self.order_ids_by_key[idempotency_key] = order.id

    def find_order_by_key(self, idempotency_key):
        order_id = self.order_ids_by_key.get(idempotency_key)
        return self.orders[order_id] if order_id is not None else None

    def restock(self, sku, qty):
        if qty <= 0:
            raise ValidationError("restock quantity must be positive")
        p = self.get_product(sku)
        p.stock += qty
        events.emit("stock.restocked", sku=sku, qty=qty, stock=p.stock)
