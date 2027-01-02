from datetime import datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_discounts_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="  save10 ")
    assert o.promo_code == "SAVE10"
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(399)  # 8.875% of 44.91
    assert o.total == Money(4890)
    receipt = render_receipt(o)
    assert "Promo SAVE10  -$4.99" in receipt
    assert "Total  $48.90" in receipt


def test_fixed_code_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_bad_code_rejects_order_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert not store.orders
    assert store.get_product("MUG-TI").stock == 40
    assert not events.EVENTS


def test_expiry_uses_shop_clock(store):
    # FIVEOFF expires 2026-12-31; New York is UTC-5 then.
    last = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last, code="FIVEOFF").discount == Money(500)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last.replace(hour=5, minute=0), code="FIVEOFF")


def test_welcome_code_is_for_new_customers_only(store):
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    # other codes have no usage limit, and other customers are unaffected
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="SAVE10")
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="SAVE10")
    place_order(store, "c2", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")


def test_codes_are_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {})
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="SAVE10")
