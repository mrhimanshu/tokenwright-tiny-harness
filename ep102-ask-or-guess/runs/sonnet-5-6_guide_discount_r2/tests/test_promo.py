from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=" save10 ")
    assert (o.promo_code, o.discount) == ("SAVE10", Money(499))
    assert o.subtotal == Money(4990)
    assert o.tax == Money(399)  # 8.875% of 44.91
    assert o.total == Money(4890)
    assert events.named("order.placed")[0]["total"] == "48.90"
    text = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in text
    assert text.endswith("Total  $48.90")


def test_fixed_discount_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.tax == o.total == Money.zero()


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])  # FIVEOFF expired in 2026
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_follows_shop_clock(store):
    # 03:59 UTC on Apr 1 is still Mar 31 in New York; 04:00 is not
    last = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY",
                    now=datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc), code="SAVE10")
