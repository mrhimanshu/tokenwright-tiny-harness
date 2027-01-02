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


def test_retry_with_same_key_returns_original_order(store):
    # Takes all the stock, so a retry must not trip the stock check either.
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again.id == first.id
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("keys", [("k1", "k2"), (None, None), ("", "")])
def test_different_or_missing_keys_place_separate_orders(store, keys):
    for key in keys:
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, idempotency_key=key)
    assert len(store.orders) == 2
    assert store.get_product("MUG-TI").stock == 38


@pytest.mark.parametrize("request_args", [
    ("c2", {"MUG-TI": 1}, "NY"),
    ("c1", {"MUG-TI": 2}, "NY"),
    ("c1", {"MUG-TI": 1}, "TX"),
])
def test_key_reused_for_different_order_is_rejected(store, request_args):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, *request_args, now=NOON, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39


def test_failed_order_does_not_use_up_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON, idempotency_key="k1")
    store.restock("LAMP-H", 1)
    place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON, idempotency_key="k1")
    assert len(store.orders) == 1


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
