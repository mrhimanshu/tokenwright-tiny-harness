from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order(store, code, cart=None, now=NOON, customer="c1", region="NY"):
    return place_order(store, customer, cart or {"MUG-TI": 2}, region, now=now, code=code)


def test_percent_code_before_tax_and_on_receipt(store):
    o = order(store, "  save10 ")
    assert (o.subtotal, o.discount, o.promo_code) == (Money(4990), Money(499), "SAVE10")
    assert o.tax == Money(399)  # 44.91 * 8.875%
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_never_below_zero(store):
    o = order(store, "TENOFF", {"LAMP-H": 1})
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_config_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"NEW": {"kind": "fixed", "value": "1.00", "expires": "2027-12-31"}})
    assert order(store, "new").discount == Money(100)


@pytest.mark.parametrize("code, now", [
    ("NOPE", NOON),
    ("", NOON),
    ("FIVEOFF", NOON),
    ("SAVE10", datetime(2027, 4, 1, 12, 0, tzinfo=timezone.utc)),
])
def test_bad_code_changes_nothing(store, code, now):
    with pytest.raises(ValidationError):
        order(store, code, now=now)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_uses_shop_timezone(store):
    # 02:00 UTC on 1 April is still 31 March in New York
    o = order(store, "SAVE10", now=datetime(2027, 4, 1, 2, 0, tzinfo=timezone.utc))
    assert o.promo_code == "SAVE10"


def test_welcome_first_order_only(store):
    assert order(store, "welcome15").discount == Money(749)  # 748.5 rounds up
    with pytest.raises(ValidationError):
        order(store, "WELCOME15")
    assert store.get_product("MUG-TI").stock == 38
    assert order(store, "WELCOME15", customer="c2").promo_code == "WELCOME15"
