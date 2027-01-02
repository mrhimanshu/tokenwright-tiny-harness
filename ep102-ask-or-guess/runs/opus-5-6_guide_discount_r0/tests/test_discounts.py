from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(281)  # 6.25% of 44.91
    assert o.total == Money(4772)
    event = events.named("order.placed")[0]
    assert event["total"] == "47.72"
    assert event["discount"] == "4.99"
    assert event["discount_code"] == "SAVE10"


def test_fixed(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(1000), Money(133), Money(1628))


def test_fixed_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == o.subtotal == Money(399)
    assert o.tax == o.total == Money.zero()


def test_case_and_spaces_ignored(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code=" save10 ")
    assert o.discount_code == "SAVE10"


@pytest.mark.parametrize("code", ["NOPE", "", 10, "FIVEOFF"])  # FIVEOFF expired 2026-12-31
def test_bad_code_rejects_order_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_day_is_inclusive_in_shop_time(store):
    # Midnight in New York after 2026-12-31 is 05:00 UTC.
    last = datetime(2027, 1, 1, 4, 59, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="FIVEOFF")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last.replace(hour=5, minute=0), code="FIVEOFF")


@pytest.mark.parametrize("code", ["SAVE10", "WELCOME15", "TENOFF"])
@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_receipt_matches_order(store, code, region):
    o = place_order(store, "c1", {"SOCK-W": 3, "MUG-TI": 1, "LAMP-H": 2}, region, now=NOON, code=code)
    lines = render_receipt(o).splitlines()
    assert f"Discount ({code})  -{o.discount}" in lines
    assert lines[-2].endswith(f"  {o.tax}")
    assert lines[-1] == f"Total  {o.total}"


def test_no_code_has_no_discount(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert o.discount == Money.zero() and o.discount_code is None
    assert "Discount" not in render_receipt(o)
