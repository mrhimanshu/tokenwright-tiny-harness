from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.models import Product
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_total_restocks_and_emits(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_refund_goods_plus_half_up_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    # 2495 cents x 0.0625 = 155.9375 -> 156
    amount = refund(store, o.id, {"MUG-TI": 1})
    assert amount == Money(2495 + 156)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_refund_rest_after_partial_sums_to_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    first = refund(store, o.id, {"MUG-TI": 1})
    rest = refund(store, o.id)
    assert first + rest == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_full_via_items_completes_status(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    assert o.status == "partially_refunded"
    refund(store, o.id, {"SOCK-W": 1})
    assert o.status == "refunded"


def test_cannot_refund_more_than_bought_counting_earlier_refunds(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_sku_not_on_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})


def test_bad_quantities(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    for bad in ({"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {}):
        with pytest.raises(ValidationError):
            refund(store, o.id, bad)
    assert o.status == "placed"


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A999999")


def test_nothing_left_to_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_half_up_tax_tie_full_refund_matches_order_total(store):
    # 40 cents x 0.0625 = 2.5 cents: checkout rounds to 2, refunds round half-up to 3.
    store.add_product(Product("PEN", "Pen", Money.from_str("0.40"), stock=10))
    o = place_order(store, "c1", {"PEN": 1, "MUG-TI": 1}, "TX", now=NOON)
    part = refund(store, o.id, {"PEN": 1})
    assert part == Money(40 + 3)
    rest = refund(store, o.id)
    assert part + rest == o.total
