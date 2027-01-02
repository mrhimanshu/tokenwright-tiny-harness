from datetime import datetime, timezone

import pytest
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.models import LineItem
from shopkit.pricing import allocate_discount
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)  # 12:00 in New York


def test_percent_code_comes_off_before_tax(store):
    # MUG-TI x2 = 49.90; SAVE10 takes 4.99 -> 44.91 net; TX 6.25% on 44.91 = 2.81
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.discount_code == "SAVE10"
    assert o.tax == Money(281)
    assert o.total == Money(4772)
    assert store.get_product("MUG-TI").stock == 38  # order still reserves stock


def test_fixed_code_bigger_than_order_is_capped_at_subtotal(store):
    # LAMP-H = 3.99, TENOFF is 10.00: discount is capped, order is free, no tax
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.tax == Money(0)
    assert o.total == Money(0)


def test_fixed_code_smaller_than_order(store):
    o = place_order(store, "c1", {"TENT-2P": 1}, "OR", now=NOON, code="tenoff")  # case-insensitive
    assert o.discount == Money(1000)
    assert o.total == Money.from_str("179.99")


def test_no_code_is_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.discount == Money(0)
    assert o.discount_code is None
    assert o.total == o.subtotal + o.tax


def test_unknown_code_rejected_without_touching_stock(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40


def test_expired_code_rejected(store):
    # FIVEOFF expired 2026-12-31
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")
    assert store.get_product("MUG-TI").stock == 40


def test_expiry_is_inclusive_on_the_shop_business_day():
    from shopkit.promos import find_code
    # SAVE10 expires 2027-03-31. 23:30 New York on that day is still valid (it is already April in UTC).
    assert find_code("SAVE10", datetime(2027, 4, 1, 3, 30, tzinfo=timezone.utc))[0] == "SAVE10"
    # 00:30 New York on 2027-04-01 is expired.
    with pytest.raises(ValidationError):
        find_code("SAVE10", datetime(2027, 4, 1, 4, 30, tzinfo=timezone.utc))


def test_allocate_discount_sums_exactly():
    items = [LineItem("A", 1, Money(1)), LineItem("B", 1, Money(1)), LineItem("C", 1, Money(1))]
    shares = allocate_discount(items, Money(2))
    assert sum(shares) == 2
    assert all(0 <= s <= 1 for s in shares)


def test_receipt_shows_promo_and_net_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    text = render_receipt(o)
    assert "Promo SAVE10  -$4.99" in text
    assert "Tax (TX 6.2500%)  $2.81" in text
    assert "Total  $47.72" in text
