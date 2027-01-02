from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(281)  # 6.25% of 44.91 = 2.806875
    assert o.total == Money(4772)
    assert events.named("order.placed")[0]["total"] == "47.72"


def test_fixed_code_and_receipt(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(1000), Money(252), Money(3096))
    text = render_receipt(o)
    assert "Subtotal  $38.44\nDiscount (TENOFF)  $-10.00\n" in text
    assert text.endswith(f"Total  {o.total}")


def test_receipt_without_code_has_no_discount_line(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert "Discount" not in render_receipt(o)


def test_discount_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_code_ignores_case_and_spaces(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="  save10 ")
    assert o.discount_code == "SAVE10"
    assert o.total == Money(2245)


def test_codes_are_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"half": {"kind": "percent", "value": "50", "expires": "2027-12-31"}})
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="HALF")
    assert o.total == Money(2495)


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_rejected_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.EVENTS == []


def test_expiry_uses_the_shops_date(store):
    # SAVE10 expires 2027-03-31; New York is UTC-4 then.
    last_minute = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute, code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute.replace(hour=4, minute=0), code="SAVE10")


def test_welcome_code_is_first_order_only(store):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=" welcome15")
    assert store.get_product("MUG-TI").stock == 39
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
