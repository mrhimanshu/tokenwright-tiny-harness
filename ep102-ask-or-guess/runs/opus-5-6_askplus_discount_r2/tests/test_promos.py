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
    assert o.tax == Money(281)  # 6.25% of 44.91 = 2.806875
    assert o.total == Money(4772)
    assert o.promo_code == "SAVE10"


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert (o.discount, o.total) == (Money(1000), Money(1495))


def test_fixed_code_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_code_ignores_case_and_outer_spaces(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=" save10 ")
    assert o.promo_code == "SAVE10"


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_bad_code_changes_nothing(store, code):
    # FIVEOFF expired 2026-12-31
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.EVENTS == []


def test_code_works_through_expiry_date_in_shop_time(store):
    # SAVE10 expires 2027-03-31; New York is UTC-4 then.
    last = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    after = datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=after, code="SAVE10")


def test_welcome15_is_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")


def test_other_codes_are_reusable(store):
    for _ in range(2):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="SAVE10")
    assert len(store.orders) == 2


def test_receipt_matches_charge(store):
    cart = {"MUG-TI": 3, "SOCK-W": 1, "LAMP-H": 1}
    for region in ("NY", "CA", "TX", "OR"):
        o = place_order(store, "c1", cart, region, now=NOON, code="SAVE10")
        lines = render_receipt(o).splitlines()
        assert lines[-3] == f"Discount (SAVE10)  -{o.discount}"
        assert lines[-2].endswith(f"  {o.tax}")
        assert lines[-1] == f"Total  {o.total}"


def test_event_carries_promo_fields_only_when_used(store):
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    promo, plain = events.named("order.placed")
    assert (promo["promo_code"], promo["discount"], promo["total"]) == ("TENOFF", "10.00", "14.95")
    assert set(plain) == {"name", "order_id", "customer_id", "total"}


def test_receipt_without_code_has_no_discount_line(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    assert "Discount" not in render_receipt(o)
