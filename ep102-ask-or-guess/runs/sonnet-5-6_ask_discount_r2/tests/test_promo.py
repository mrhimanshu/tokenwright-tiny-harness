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
    assert (o.subtotal, o.discount) == (Money(4990), Money(499))
    assert (o.tax, o.total) == (Money(399), Money(4890))
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])  # FIVEOFF ended in 2026
def test_bad_code_rejects_order_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_day_is_inclusive_in_shop_time(store):
    last_evening = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)  # 23:59 Mar 31 in New York
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_evening, code="SAVE10")
    next_day = datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=next_day, code="SAVE10")


def test_welcome_code_is_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
