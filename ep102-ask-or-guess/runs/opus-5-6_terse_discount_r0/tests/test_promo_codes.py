from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert (o.subtotal, o.discount, o.code) == (Money(4990), Money(499), "SAVE10")
    assert o.tax == Money(281)  # 6.25% of 44.91
    assert o.total == Money(4772)
    assert events.named("order.placed")[0]["total"] == "47.72"


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert o.total == Money(1495)


def test_fixed_code_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])  # FIVEOFF expired 2026-12-31
def test_bad_code_places_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.EVENTS == []


def test_code_works_through_its_last_day_in_shop_time(store):
    # New York is UTC-5 here, so the day ends at 05:00 UTC.
    last_minute = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    midnight = datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute, code="FIVEOFF")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=midnight, code="FIVEOFF")


def test_receipt_shows_discount_and_matches_charge(store):
    cart = {"TENT-2P": 1, "MUG-TI": 3, "SOCK-W": 5, "LAMP-H": 1}
    o = place_order(store, "c1", cart, "NY", now=NOON, code="WELCOME15")
    lines = render_receipt(o).splitlines()
    assert f"Discount (WELCOME15)  -{o.discount}" in lines
    assert lines[-2].endswith(f"  {o.tax}")
    assert lines[-1] == f"Total  {o.total}"


def test_receipt_without_code_has_no_discount_line(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert "Discount" not in render_receipt(o)
