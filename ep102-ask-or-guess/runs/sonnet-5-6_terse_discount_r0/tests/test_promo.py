from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=" save10 ")
    assert (o.subtotal, o.discount, o.tax, o.total) == (Money(4990), Money(499), Money(399), Money(4890))
    assert o.promo_code == "SAVE10"
    assert events.named("order.placed")[0]["total"] == "48.90"
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_never_goes_negative(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", 10, "FIVEOFF"])  # FIVEOFF expired in 2026
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_follows_shop_clock(store):
    # 03:59 UTC on April 1 is still March 31 in New York; 04:00 is not.
    late = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=late, code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=late.replace(hour=4, minute=0), code="SAVE10")
