from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_total_and_restocks(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "LAMP-H": 1}, "NY", now=NOON)
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("LAMP-H").stock == 8
    ev = events.named("order.refunded")
    assert len(ev) == 1 and ev[0]["order_id"] == o.id


def test_partial_refund_goods_plus_half_up_tax(store):
    o = place_order(store, "c1", {"TENT-2P": 1, "MUG-TI": 2}, "NY", now=NOON)
    # 2 mugs = 4990 cents; NY 0.08875 -> 442.8625 -> 443 cents of tax
    got = refund(store, o.id, {"MUG-TI": 2})
    assert got == Money(4990 + 443)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("TENT-2P").stock == 11  # tent not returned


def test_tax_rounds_half_up_not_bankers(store):
    # goods 8 cents x TX 0.0625 = 0.5 cents -> rounds half-up to 1 cent (banker's would give 0)
    from shopkit.models import Product
    store.add_product(Product("X-HALF", "half", Money(8), stock=5))
    o = place_order(store, "c1", {"X-HALF": 1}, "TX", now=NOON)
    assert refund(store, o.id, {"X-HALF": 1}) == Money(9)


def test_full_refund_equals_order_total_even_on_rounding_edge(store):
    from shopkit.models import Product
    store.add_product(Product("X-HALF", "half", Money(8), stock=5))
    o = place_order(store, "c1", {"X-HALF": 1}, "TX", now=NOON)
    assert o.total == Money(8)
    assert refund(store, o.id) == o.total


def test_partial_then_rest_is_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 3}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert refund(store, o.id) == Money(2 * 2495)
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_counts_earlier_refunds(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    # failed call must not change anything
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "partially_refunded"


def test_sku_not_on_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})


def test_bad_qty(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    for bad in (0, -1, 1.5, True):
        with pytest.raises(ValidationError):
            refund(store, o.id, {"MUG-TI": bad})


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")


def test_nothing_left_to_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
