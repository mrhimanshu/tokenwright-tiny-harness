from datetime import datetime, timezone
import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def assert_rejected(store, code, now=NOON, customer="c1"):
    stock = store.get_product("MUG-TI").stock
    orders, seq, n_events = dict(store.orders), store._seq, len(events.EVENTS)
    with pytest.raises(ValidationError):
        place_order(store, customer, {"MUG-TI": 1}, "NY", now=now, code=code)
    assert store.get_product("MUG-TI").stock == stock
    assert (store.orders, store._seq, len(events.EVENTS)) == (orders, seq, n_events)


def test_percent_code_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON, code="SAVE10")
    assert o.subtotal == Money(6339)
    assert o.discount == Money(634)
    assert o.tax == Money(506)  # 57.05 * 8.875%
    assert o.total == Money(6211)
    assert events.named("order.placed")[0]["total"] == "62.11"


def test_fixed_code_and_receipt(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(1000), Money(93), Money(1588))
    receipt = render_receipt(o)
    assert "Subtotal  $24.95\nDiscount  $-10.00\n" in receipt
    assert receipt.endswith(f"Total  {o.total}")


def test_discount_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_code_ignores_case_and_spaces(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="  tenOff ")
    assert o.total == Money(1495)


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_unknown_or_expired_code_changes_nothing(store, code):
    assert_rejected(store, code)


def test_expiry_is_inclusive_on_the_shop_clock(store):
    # 2027-04-01 03:59 UTC is still 23:59 on 31 March in New York.
    last = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="SAVE10")
    assert_rejected(store, "SAVE10", now=datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc))


def test_welcome_code_is_first_order_only(store):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    assert_rejected(store, " welcome15 ")
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")


def test_codes_are_read_at_call_time(store, monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {"HALF": {"kind": "percent", "value": "50", "expires": "2027-12-31"}})
    o = place_order(store, "c1", {"LAMP-H": 2}, "OR", now=NOON, code="half")
    assert o.total == Money(399)
    assert_rejected(store, "SAVE10")


def test_receipt_without_code_has_no_discount_line(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert o.discount == Money(0)
    assert "Discount" not in render_receipt(o)
