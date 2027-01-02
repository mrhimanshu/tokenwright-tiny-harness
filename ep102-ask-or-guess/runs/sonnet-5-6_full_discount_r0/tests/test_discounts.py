from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order(store, code, cart=None, region="NY", now=NOON, customer="c1"):
    return place_order(store, customer, cart or {"MUG-TI": 2}, region, now=now, code=code)


def test_percent_code_is_applied_before_tax_and_shown_on_receipt(store):
    o = order(store, "  save10 ")
    assert o.subtotal == Money(4990)
    assert o.meta == {"promo_code": "SAVE10", "discount": Money(499)}
    assert o.tax == Money(399)  # 44.91 * 8.875%
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert f"Total  {o.total}" in receipt


def test_fixed_code(store):
    o = order(store, "TENOFF", region="OR")
    assert o.total == Money(3990)


def test_discount_never_goes_below_zero(store):
    o = order(store, "TENOFF", cart={"LAMP-H": 1})
    assert (o.tax, o.total) == (Money(0), Money(0))
    assert o.meta["discount"] == Money(399)


def test_config_is_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"NEW": {"kind": "fixed", "value": "1.00", "expires": "2027-12-31"}})
    assert order(store, "new", region="OR").total == Money(4890)


def test_expiry_uses_the_shop_day(store):
    # 03:00 UTC on 1 April is still 31 March in New York
    order(store, "SAVE10", now=datetime(2027, 4, 1, 3, 0, tzinfo=timezone.utc))
    with pytest.raises(ValidationError):
        order(store, "SAVE10", now=datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_rejected_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        order(store, code)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.EVENTS == []


def test_welcome_is_first_order_only(store):
    order(store, "welcome15")
    with pytest.raises(ValidationError):
        order(store, "WELCOME15")
    assert store.get_product("MUG-TI").stock == 38
    order(store, "WELCOME15", customer="c2")
