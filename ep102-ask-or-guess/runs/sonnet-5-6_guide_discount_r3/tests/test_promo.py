from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_discounts_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 1}, "NY", now=NOON, code=" save10 ")
    assert o.subtotal == Money(2894)
    assert o.discount == Money(289)
    assert o.tax == Money(231)  # 26.05 * 8.875%
    assert o.total == Money(2836)
    assert o.promo_code == "SAVE10"
    event = events.named("order.placed")[0]
    assert (event["total"], event["discount"], event["promo_code"]) == ("28.36", "2.89", "SAVE10")
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$2.89" in receipt
    assert "Total  $28.36" in receipt


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.tax == o.total == Money.zero()


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_bad_code_rejected_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_follows_shop_clock(store):
    # 04:59 UTC on Jan 1 is still Dec 31 in New York; 05:00 UTC is not.
    last = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last, code="FIVEOFF").total == Money(1995)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last.replace(hour=5, minute=0), code="FIVEOFF")
