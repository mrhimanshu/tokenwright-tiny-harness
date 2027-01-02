from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=" save10 ")
    assert o.promo_code == "SAVE10"
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(399)  # 8.875% of 44.91
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert f"Total  {o.total}" in receipt


def test_fixed_discount_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.tax == o.total == Money.zero()
    assert "Total  $0.00" in render_receipt(o)


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_bad_code_places_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert not store.orders
    assert store.get_product("MUG-TI").stock == 40
    assert not events.EVENTS


def test_code_expires_at_midnight_shop_time(store):
    # 04:59 UTC on Jan 1 is still Dec 31 in New York
    last = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last, code="FIVEOFF").total == Money(1995)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", code="FIVEOFF",
                    now=datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc))
