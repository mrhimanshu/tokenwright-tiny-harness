from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_taxes_discounted_amount(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=" save10 ")
    assert (o.promo_code, o.subtotal, o.discount) == ("SAVE10", Money(4990), Money(499))
    assert (o.tax, o.total) == (Money(399), Money(4890))
    assert events.named("order.placed")[0]["total"] == "48.90"
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_caps_at_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_bad_code_rejects_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_valid_through_expiry_date_in_shop_time(store):
    # 04:59 UTC on Jan 1 is still Dec 31 in New York; 05:00 is not.
    last = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="FIVEOFF")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last.replace(hour=5, minute=0), code="FIVEOFF")


def test_welcome_code_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="welcome15")
    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")


def test_checkout_tax_matches_receipt(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1, "LAMP-H": 1}, "NY", now=NOON)
    assert o.tax == o.subtotal.times_rate("0.08875")
    assert f"Total  {o.total}" in render_receipt(o)
