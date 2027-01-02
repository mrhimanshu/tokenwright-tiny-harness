from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order(store, code, cart=None, customer="c1", now=NOON, region="NY"):
    return place_order(store, customer, cart or {"MUG-TI": 2}, region, now=now, code=code)


def test_percent_code_taxes_discounted_amount(store):
    o = order(store, " save10 ")
    assert o.promo_code == "SAVE10"
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(399)  # 44.91 * 8.875%
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_is_capped_at_subtotal(store):
    o = order(store, "TENOFF", {"LAMP-H": 1})
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", [None, "", "  "])
def test_no_code(store, code):
    o = order(store, code)
    assert o.promo_code is None
    assert o.discount == Money(0)
    assert "Discount" not in render_receipt(o)


@pytest.mark.parametrize("code", ["NOPE", "FIVEOFF", 10])
def test_bad_code_places_nothing(store, code):
    with pytest.raises(ValidationError):
        order(store, code)
    assert not store.orders
    assert store.get_product("MUG-TI").stock == 40
    assert not events.named("order.placed")


def test_expiry_is_end_of_day_in_shop_time(store):
    # SAVE10 expires 2027-03-31; New York is UTC-4 then.
    order(store, "SAVE10", now=datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc))
    with pytest.raises(ValidationError):
        order(store, "SAVE10", now=datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc))


def test_welcome_code_is_first_order_only(store):
    first = order(store, "WELCOME15")
    with pytest.raises(ValidationError):
        order(store, "WELCOME15")
    order(store, "WELCOME15", customer="c2")
    first.status = "cancelled"
    order(store, "WELCOME15")


def test_other_codes_are_reusable(store):
    order(store, "SAVE10")
    order(store, "SAVE10")
    assert len(store.orders) == 2
