from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_discounts_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=" save10 ")
    assert (o.promo_code, o.discount) == ("SAVE10", Money(499))
    assert o.subtotal == Money(4990)
    assert o.tax == Money(399)  # 8.875% of 44.91
    assert o.total == Money(4890)
    assert events.named("order.placed")[0]["total"] == "48.90"
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert f"Total  {o.total}" in receipt


def test_fixed_code_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_code_lasts_through_expiry_day_on_shop_clock(store):
    # 03:00 UTC on Apr 1 is still Mar 31 in New York.
    late = datetime(2027, 4, 1, 3, 0, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=late, code="SAVE10").discount > Money(0)


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])  # FIVEOFF expired in 2026
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS
