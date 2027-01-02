from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_money_basics():
    assert Money.from_str("1.005") == Money(101)
    assert str(Money(1234)) == "$12.34"
    assert Money(1000).times_rate("0.08875") == Money(89)


def test_place_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.subtotal == Money.from_str("49.90")
    assert o.total == o.subtotal + o.tax
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.placed")[0]["order_id"] == o.id


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_idempotent_retry_returns_original(store):
    o1 = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    o2 = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    assert o1 is o2
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38  # decremented once
    assert len(events.named("order.placed")) == 1


def test_idempotency_keys_scoped_per_customer(store):
    o1 = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, idempotency_key="k1")
    o2 = place_order(store, "c2", {"MUG-TI": 1}, "TX", now=NOON, idempotency_key="k1")
    assert o1.id != o2.id
    assert o2.customer_id == "c2"
    assert store.get_product("MUG-TI").stock == 38


def test_idempotency_key_reuse_with_different_cart_or_region_rejected(store):
    place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 3}, "TX", now=NOON, idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38


def test_idempotent_retry_after_stock_gone_still_returns_original(store):
    o1 = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k1")
    o2 = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k1")
    assert o1 is o2
    assert store.get_product("LAMP-H").stock == 0


def test_no_key_creates_separate_orders(store):
    o1 = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    o2 = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    assert o1.id != o2.id
    assert store.get_product("MUG-TI").stock == 38


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
