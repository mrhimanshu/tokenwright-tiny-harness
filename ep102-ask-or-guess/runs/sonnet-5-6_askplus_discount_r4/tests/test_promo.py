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
    assert (o.code, o.subtotal, o.discount) == ("SAVE10", Money(4990), Money(499))
    assert (o.tax, o.total) == (Money(399), Money(4890))
    event = events.named("order.placed")[0]
    assert (event["code"], event["discount"], event["total"]) == ("SAVE10", "4.99", "48.90")
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_never_goes_negative(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_code_valid_through_expiry_date_in_shop_time(store):
    # 04:59 UTC on 1 Jan is still 31 Dec in New York
    last = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last, code="FIVEOFF").discount == Money(500)
    after = datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=after, code="FIVEOFF")


def test_welcome_code_is_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")


def test_other_codes_are_reusable(store):
    for _ in range(2):
        assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF").discount == Money(1000)


def test_checkout_and_receipt_round_tax_the_same_way(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1}, "NY", now=NOON)
    # per line this would be 221 + 120 = 341; once on 38.44 it is 341.155 -> 341
    assert f"Tax (NY 8.87500%)  {o.tax}" in render_receipt(o)
    assert f"Total  {o.total}" in render_receipt(o)
