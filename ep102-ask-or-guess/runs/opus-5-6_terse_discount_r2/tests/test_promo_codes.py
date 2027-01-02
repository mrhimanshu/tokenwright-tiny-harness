from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2026, 11, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.promo_code == "SAVE10"
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(281)  # 6.25% of 44.91
    assert o.total == Money(4772)
    assert events.named("order.placed")[0]["total"] == "47.72"


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert o.total == Money(1495)


def test_fixed_code_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert (o.tax, o.total) == (Money(0), Money(0))


def test_receipt_matches_charge(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 3, "LAMP-H": 1}, "NY", now=NOON, code="WELCOME15")
    lines = render_receipt(o).splitlines()
    assert f"Discount (WELCOME15)  {-o.discount}" in lines
    assert lines[-1] == f"Total  {o.total}"


def test_no_code_is_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    assert o.promo_code is None
    assert o.discount == Money(0)
    assert o.total == Money(2495)
    assert "Discount" not in render_receipt(o)


def test_code_is_valid_through_expiry_day_in_shop_time(store):
    # FIVEOFF expires 2026-12-31; New York is UTC-5 then.
    last_minute = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last_minute, code="FIVEOFF")
    assert o.total == Money(1995)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last_minute.replace(hour=5, minute=0), code="FIVEOFF")


def test_bad_code_places_nothing(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="NOPE")
    assert store.orders == {}
    assert store.get_product("MUG-TI").stock == 40
    assert events.EVENTS == []
