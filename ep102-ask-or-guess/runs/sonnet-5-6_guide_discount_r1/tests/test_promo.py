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
    assert o.promo_code == "SAVE10"
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(399)  # 44.91 * 8.875%
    assert o.total == Money(4890)
    assert events.named("order.placed")[0]["total"] == "48.90"
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert f"Total  {o.total}" in receipt


def test_fixed_discount_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.tax == o.total == Money.zero()


@pytest.mark.parametrize("code", ["NOPE", "", 10, "FIVEOFF"])  # FIVEOFF ended 2026-12-31
def test_bad_code_places_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert not store.orders
    assert store.get_product("MUG-TI").stock == 40
    assert not events.EVENTS


def test_expiry_follows_shop_clock(store):
    # 04:59 UTC on 1 Jan is still 31 Dec in New York
    last = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last, code="FIVEOFF").discount == Money(500)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last.replace(hour=5, minute=0), code="FIVEOFF")
