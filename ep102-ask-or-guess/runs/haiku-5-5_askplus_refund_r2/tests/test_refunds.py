from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError, NotFound
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_marks_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    amount = refund(store, o.id)
    # 2 x 24.95 = 49.90, tax 6.25% of 49.90 = 3.11875 -> 3.12
    assert amount == Money.from_str("49.90") + Money(312)
    assert store.get_product("MUG-TI").stock == 40
    assert o.status == "refunded"
    ev = events.named("order.refunded")[0]
    assert ev["order_id"] == o.id and ev["status"] == "refunded"


def test_partial_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "OR", now=NOON)  # OR has 0% tax
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money.from_str("24.95")
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39

    rest = refund(store, o.id)  # everything still outstanding
    assert rest == Money.from_str("24.95") + Money.from_str("13.49")
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100


def test_cannot_refund_more_than_outstanding(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    # failed call changed nothing
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_sku_not_on_order(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})


def test_bad_quantity(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    for bad in (0, -1, "1", 1.0):
        with pytest.raises(ValidationError):
            refund(store, o.id, {"MUG-TI": bad})


def test_nothing_left_to_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_cancelled_order_cannot_be_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
