from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_taxes_discounted_subtotal(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(281)  # 6.25% of 44.91
    assert o.total == Money(4772)
    assert o.promo_code == "SAVE10"
    event = events.named("order.placed")[0]
    assert (event["total"], event["promo_code"], event["discount"]) == ("47.72", "SAVE10", "4.99")


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert o.total == Money(1495)


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.tax == o.total == Money(0)


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])  # FIVEOFF expired 2026-12-31
def test_bad_code_leaves_no_trace(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.EVENTS == []


def test_code_expires_at_end_of_day_in_shop_time(store):
    # SAVE10 expires 2027-03-31; New York is UTC-4 then.
    last_minute = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    midnight = datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute, code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=midnight, code="SAVE10")


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_receipt_matches_charge(store, region):
    cart = {"MUG-TI": 1, "SOCK-W": 3, "LAMP-H": 1}
    o = place_order(store, "c1", cart, region, now=NOON, code="WELCOME15")
    lines = render_receipt(o).splitlines()
    assert lines[-3] == f"Discount (WELCOME15)  -{o.discount}"
    assert lines[-2].endswith(f"  {o.tax}")
    assert lines[-1] == f"Total  {o.total}"


def test_receipt_without_code_is_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert render_receipt(o).splitlines()[-3:] == ["Subtotal  $49.90", "Tax (TX 6.2500%)  $3.12", "Total  $53.02"]
