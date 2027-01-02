from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    # MUG-TI x2 = 49.90; SAVE10 = 4.99 off; TX 6.25% tax on 44.91 = 2.81
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money.from_str("49.90")
    assert o.discount == Money.from_str("4.99")
    assert o.tax == Money.from_str("2.81")
    assert o.total == Money.from_str("47.72")
    assert o.code == "SAVE10"
    assert events.named("order.placed")[0]["code"] == "SAVE10"


def test_code_is_case_and_whitespace_insensitive(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code=" save10 ")
    assert o.code == "SAVE10"


def test_blank_code_means_no_discount(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="  ")
    assert o.discount == Money.zero()
    assert o.code is None


def test_no_code_matches_old_totals(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.discount == Money.zero()
    assert o.total == o.subtotal + o.tax


def test_fixed_code_reduces_taxable_amount(store):
    # 49.90 - 10.00 = 39.90 taxable; 6.25% of 39.90 = 2.49375 -> 2.49
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="TENOFF")
    assert o.discount == Money.from_str("10.00")
    assert o.tax == Money.from_str("2.49")
    assert o.total == Money.from_str("42.39")


def test_fixed_discount_bigger_than_order_is_capped(store):
    # LAMP-H is 3.99, less than the 10.00 TENOFF amount
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money.from_str("3.99")
    assert o.tax == Money.zero()
    assert o.total == Money.zero()


def test_fixed_discount_spans_lines_in_order(store):
    o = place_order(store, "c1", {"TENT-2P": 1, "MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert o.discount == Money.from_str("10.00")
    assert o.total == Money.from_str("189.99") + Money.from_str("24.95") - Money.from_str("10.00")


def test_unknown_code_rejected_and_nothing_reserved(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.named("order.placed") == []


def test_expired_code_rejected(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")
    assert store.get_product("MUG-TI").stock == 40


def test_expiry_is_end_of_day_in_shop_timezone():
    from shopkit.promo import line_discounts
    from shopkit.models import LineItem
    items = [LineItem("MUG-TI", 1, Money.from_str("24.95"))]
    # FIVEOFF expires 2026-12-31 (America/New_York). 23:30 ET on the 31st is still valid.
    line_discounts(items, "FIVEOFF", datetime(2027, 1, 1, 4, 30, tzinfo=timezone.utc))
    with pytest.raises(ValidationError):
        # 00:00 ET on 2027-01-01
        line_discounts(items, "FIVEOFF", datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc))


def test_receipt_shows_discount_and_matches_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    text = render_receipt(o)
    assert "Promo SAVE10  -$4.99" in text
    assert f"Total  {o.total}" in text


def test_receipt_without_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    text = render_receipt(o)
    assert "Promo" not in text
    assert f"Total  {o.subtotal + o.tax}" in text
