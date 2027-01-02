from dataclasses import dataclass, field
from datetime import datetime

from .money import Money


@dataclass
class Product:
    sku: str
    name: str
    price: Money
    stock: int = 0
    reorder_level: int = 0  # warehouse wants a heads-up at this level


@dataclass
class LineItem:
    sku: str
    qty: int
    unit_price: Money

    @property
    def amount(self):
        return self.unit_price * self.qty


@dataclass
class Order:
    id: str
    customer_id: str
    items: list
    region: str
    created_at: datetime  # timezone-aware, UTC
    subtotal: Money
    tax: Money
    total: Money
    status: str = "placed"
    meta: dict = field(default_factory=dict)
    discount: Money = field(default_factory=Money.zero)  # promo discount, already taken off before tax
    discount_code: str | None = None
