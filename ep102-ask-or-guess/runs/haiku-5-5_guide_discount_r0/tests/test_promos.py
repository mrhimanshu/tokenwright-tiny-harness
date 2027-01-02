from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.pricing import compute_totals
from shopkit.models import LineItem

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.subtotal == Money.from_str("49.90")
    assert o.tax == Money(312)  # 4990 * 0.0625 = 311.875 -> per-line round
    assert o.meta == {}


def test_percent_code_discounts_before_tax(store):
    o = place_order(store, "c1", {"TENT-2P": 1}, "NY", now=NOON, code="SAVE10")
    # 189.99 - 10% = 170.991 -> discount 18.999 -> 19.00; subtotal 170.99
    assert o.subtotal == Money.from_str("170.99")
    assert o.tax == Money(round(17099 * 0.08875))
    assert o.total == o.subtotal + o.tax
    assert o.meta == {"promo_code": "SAVE10", "discount": "19.00"}
    assert store.get_product("TENT-2P").stock == 11


def test_code_is_case_insensitive(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code=" tenoff ")
    assert o.meta["promo_code"] == "TENOFF"


def test_fixed_discount_spread_across_lines_sums_exactly(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1}, "OR", now=NOON, code="TENOFF")
    # 24.95 + 13.49 = 38.44, minus 10.00
    assert o.subtotal == Money(3844 - 1000)
    assert o.total == o.subtotal + o.tax


def test_fixed_discount_bigger_than_order_makes_it_free(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.subtotal == Money.zero()
    assert o.tax == Money.zero()
    assert o.total == Money.zero()
    assert o.meta["discount"] == "3.99"
    assert store.get_product("LAMP-H").stock == 7


def test_unknown_code_rejected_before_stock_taken(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.named("order.placed") == []


def test_expired_code_rejected(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="FIVEOFF")
    assert store.get_product("MUG-TI").stock == 40


def test_code_valid_through_whole_expiry_day_in_shop_time(store):
    # 2026-12-31 12:00 UTC is still Dec 31 in New York
    ok = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=ok, code="FIVEOFF")
    assert o.meta["discount"] == "5.00"
    # 2027-01-01 04:59 UTC is still Dec 31 in New York (UTC-5)
    late = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=late, code="FIVEOFF")
    # 2027-01-01 05:00 UTC is Jan 1 in New York
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=datetime(2027, 1, 1, 5, tzinfo=timezone.utc), code="FIVEOFF")


def test_compute_totals_allocation_never_exceeds_gross():
    items = [LineItem("A", 1, Money(1)), LineItem("B", 1, Money(1)), LineItem("C", 1, Money(1))]
    subtotal, tax, tot = compute_totals(items, "OR", Money(2))
    assert subtotal == Money(1)
    assert tot == subtotal + tax
