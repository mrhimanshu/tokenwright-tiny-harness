from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON, code="SAVE10")
    assert o.subtotal == Money(6339)
    assert o.discount == Money(634)
    assert o.tax == Money(506)  # 57.05 * 8.875%
    assert o.total == Money(6211)
    assert events.named("order.placed")[0]["total"] == "62.11"


def test_fixed_code_and_receipt(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=" tenoff ")
    assert (o.discount, o.tax, o.total) == (Money(1000), Money(133), Money(1628))
    assert o.promo_code == "TENOFF"
    receipt = render_receipt(o)
    assert "Discount (TENOFF)  $-10.00" in receipt
    assert f"Total  {o.total}" in receipt


def test_discount_stops_at_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == o.subtotal
    assert o.tax == o.total == Money.zero()


def test_no_code_leaves_receipt_alone(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert o.discount == Money.zero()
    assert "Discount" not in render_receipt(o)


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.EVENTS == []


def test_expiry_uses_shop_day_and_is_inclusive(store):
    # 23:59 on Dec 31 in New York, already Jan 1 in UTC.
    last_minute = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute, code="FIVEOFF")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute.replace(hour=5, minute=0), code="FIVEOFF")


def test_welcome15_first_order_only(store):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="welcome15")
    assert store.get_product("MUG-TI").stock == 39
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")


def test_codes_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"Half": {"kind": "percent", "value": "50", "expires": "2027-12-31"}})
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="half")
    assert o.total == Money(2495)
