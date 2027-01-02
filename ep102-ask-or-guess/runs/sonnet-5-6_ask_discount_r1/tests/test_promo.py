from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_discounts_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="save10")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(399)  # 8.875% of 44.91
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_code_lasts_through_expiry_day_in_shop_time(store):
    last_evening = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)  # Mar 31, 23:59 in New York
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last_evening, code="SAVE10")
    assert o.discount == Money(250)  # 249.5 cents rounds half-up


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_bad_code_rejects_order_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_no_code_has_no_discount_line(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert o.discount == Money(0)
    assert "Discount" not in render_receipt(o)


def test_discounts_are_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {})
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="SAVE10")
