from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_taxes_discounted_subtotal(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="  save10 ")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(399)
    assert o.total == Money(4890)
    assert o.promo_code == "SAVE10"
    event = events.named("order.placed")[0]
    assert (event["promo_code"], event["discount"]) == ("SAVE10", "4.99")
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert f"Total  {o.total}" in receipt


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "FIVEOFF", "", 10])
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_is_end_of_day_in_shop_time(store):
    last_minute = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)  # Dec 31, 23:59 New York
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute, code="FIVEOFF")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY",
                    now=datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc), code="FIVEOFF")


def test_welcome_code_is_first_order_only(store):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="welcome15")
    assert store.get_product("MUG-TI").stock == 39
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")


def test_other_codes_can_be_reused(store):
    for _ in range(2):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="SAVE10")


def test_receipt_matches_charge_without_code(store):
    # Per-line rounding used to differ from the receipt here.
    o = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 1}, "NY", now=NOON)
    assert o.tax == Money(257)  # per-line rounding gave 256
    assert f"Total  {o.total}" in render_receipt(o)
    assert "Discount" not in render_receipt(o)
