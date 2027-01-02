from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order(store, code, customer="c1", now=NOON, region="NY"):
    return place_order(store, customer, {"MUG-TI": 2}, region, now=now, code=code)


def test_percent_code_is_applied_before_tax(store):
    o = order(store, "  save10 ")
    assert (o.subtotal, o.discount, o.promo_code) == (Money(4990), Money(499), "SAVE10")
    assert o.tax == Money(399)  # 44.91 * 8.875%
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "$3.99" in receipt and "Total  $48.90" in receipt


def test_fixed_code(store):
    o = order(store, "TENOFF", region="OR")
    assert o.total == Money(3990)


def test_discount_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        order(store, code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders and not events.EVENTS


def test_expiry_day_follows_shop_clock(store):
    # 03:00 UTC on April 1 is still March 31 in New York
    assert order(store, "SAVE10", now=datetime(2027, 4, 1, 3, tzinfo=timezone.utc))
    with pytest.raises(ValidationError):
        order(store, "SAVE10", now=datetime(2027, 4, 1, 5, tzinfo=timezone.utc))


def test_welcome_is_first_order_only(store):
    order(store, "welcome15")
    with pytest.raises(ValidationError):
        order(store, "WELCOME15")
    assert store.get_product("MUG-TI").stock == 38
    assert order(store, "WELCOME15", customer="c2")


def test_codes_are_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"HALF": {"kind": "percent", "value": "50", "expires": "2027-12-31"}})
    assert order(store, "half", region="OR").total == Money(2495)
