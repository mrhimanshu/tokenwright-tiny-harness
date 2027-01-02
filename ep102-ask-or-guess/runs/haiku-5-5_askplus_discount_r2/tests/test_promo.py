from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    # MUG-TI x2 = $49.90 subtotal; SAVE10 = $4.99; TX tax 6.25% on $44.91 = $2.81
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.tax == Money(281)
    assert o.total == Money(4772)
    assert o.meta["promo_code"] == "SAVE10"
    assert o.meta["discount"] == Money(499)


def test_code_is_case_and_whitespace_insensitive(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="  save10 ")
    assert o.meta["promo_code"] == "SAVE10"


def test_no_code_is_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.total == o.subtotal + o.tax
    assert o.meta == {}


def test_fixed_code_applies_in_full_when_order_is_large(store):
    store.get_product("MUG-TI").price = Money(700)
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="TENOFF")
    assert o.meta["discount"] == Money(1000)
    assert o.total == Money(400)


def test_fixed_cap_never_negative(store):
    store.get_product("MUG-TI").price = Money(500)
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="TENOFF")
    assert o.meta["discount"] == Money(500)
    assert o.total == Money(0)
    assert o.tax == Money(0)


def test_unknown_code_rejected_before_stock_moves(store):
    before = store.get_product("MUG-TI").stock
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == before
    assert store.orders == {}


def test_expired_code_rejected(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")


def test_expiry_is_inclusive_through_shop_day(store):
    # 2027-03-31 23:30 New York == 2027-04-01 03:30 UTC; still valid on the shop's clock.
    late = datetime(2027, 4, 1, 3, 30, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=late, code="SAVE10")
    assert o.meta["promo_code"] == "SAVE10"
    # Next shop day is expired.
    after = datetime(2027, 4, 1, 12, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=after, code="SAVE10")


def test_event_payload_has_post_discount_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    ev = events.named("order.placed")[-1]
    assert ev["total"] == o.total.plain()
    assert set(ev) >= {"order_id", "customer_id", "total"}
