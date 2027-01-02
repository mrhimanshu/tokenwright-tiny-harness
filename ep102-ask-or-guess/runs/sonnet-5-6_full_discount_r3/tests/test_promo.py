from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def buy(store, code, now=NOON, cart=None, region="NY"):
    return place_order(store, "c1", cart or {"MUG-TI": 2}, region, now=now, code=code)


@pytest.mark.parametrize("code, off", [(" save10 ", "4.99"), ("TenOff", "10.00")])
def test_discount_comes_off_before_tax(store, code, off):
    o = buy(store, code)
    taxable = o.subtotal - Money.from_str(off)
    assert o.tax == taxable.times_rate(config.TAX_RATES["NY"])
    assert o.total == taxable + o.tax
    receipt = render_receipt(o)
    assert f"-${off}" in receipt
    assert f"Total  {o.total}" in receipt


def test_never_below_zero(store):
    o = buy(store, "TENOFF", cart={"LAMP-H": 1})
    assert o.tax == o.total == Money.zero()


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_rejected_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        buy(store, code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_uses_shop_date(store):
    # 03:00 UTC on 1 April is still 31 March in New York
    assert buy(store, "SAVE10", now=datetime(2027, 4, 1, 3, 0, tzinfo=timezone.utc))
    with pytest.raises(ValidationError):
        buy(store, "SAVE10", now=datetime(2027, 4, 1, 5, 0, tzinfo=timezone.utc))


def test_welcome_first_order_only(store):
    buy(store, "welcome15")
    with pytest.raises(ValidationError):
        buy(store, "WELCOME15")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38


def test_config_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"NEW": {"kind": "fixed", "value": "1.00", "expires": "2027-12-31"}})
    assert buy(store, "new", region="OR").total == Money.from_str("48.90")
