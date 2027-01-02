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
    assert (o.subtotal, o.discount, o.tax, o.total) == (Money(4990), Money(499), Money(399), Money(4890))
    assert o.promo_code == "SAVE10"
    assert events.named("order.placed")[0]["total"] == "48.90"
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_bad_code_rejects_order_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_follows_shop_clock(store):
    # SAVE10 expires 2027-03-31; New York is UTC-4 then.
    last_minute = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute, code="SAVE10").discount.cents
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc), code="SAVE10")
