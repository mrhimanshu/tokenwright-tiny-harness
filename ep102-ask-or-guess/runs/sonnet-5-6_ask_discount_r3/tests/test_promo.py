from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_discount_comes_off_before_tax_and_receipt_matches(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(399)  # 44.91 * 8.875%
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert f"Total  {o.total}" in receipt


def test_fixed_discount_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.total == Money.zero()


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])  # FIVEOFF expired in 2026
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert not store.orders
    assert store.get_product("MUG-TI").stock == 40
    assert not events.EVENTS


def test_expiry_follows_shop_clock(store):
    # 03:59 UTC on April 1 is still March 31 in New York; 04:00 is not.
    place_order(store, "c1", {"MUG-TI": 1}, "NY", code="SAVE10",
                now=datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc))
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", code="SAVE10",
                    now=datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc))


def test_welcome_code_is_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
