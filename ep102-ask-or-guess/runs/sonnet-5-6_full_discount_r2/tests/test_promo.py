from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def buy(store, code, now=NOON, customer="c1", region="NY"):
    return place_order(store, customer, {"MUG-TI": 2}, region, now=now, code=code)


def test_percent_code_taxes_discounted_subtotal(store):
    o = buy(store, "  save10 ")
    assert (o.subtotal, o.discount, o.promo_code) == (Money(4990), Money(499), "SAVE10")
    assert o.tax == Money(399)  # 44.91 * 8.875%
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert f"Total  {o.total}" in receipt


def test_fixed_code_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_codes_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"NEW": {"kind": "fixed", "value": "1.00", "expires": "2027-12-31"}})
    assert buy(store, "new").discount == Money(100)


def test_expiry_uses_shop_date(store):
    # 03:00 UTC on April 1 is still March 31 in New York
    buy(store, "SAVE10", now=datetime(2027, 4, 1, 3, 0, tzinfo=timezone.utc))
    with pytest.raises(ValidationError):
        buy(store, "SAVE10", now=datetime(2027, 4, 1, 5, 0, tzinfo=timezone.utc))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        buy(store, code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_welcome_only_on_first_order(store):
    buy(store, "WELCOME15")
    with pytest.raises(ValidationError):
        buy(store, "welcome15")
    assert store.get_product("MUG-TI").stock == 38
    assert len(store.orders) == 1
    buy(store, "WELCOME15", customer="c2")
