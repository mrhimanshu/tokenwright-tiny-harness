from datetime import datetime, timezone

import pytest
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_subtotal_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="save10")
    # 49.90 gross, 10% off = 4.99 -> 44.91 net; TX 6.25% of 44.91 = 2.81
    assert o.subtotal == Money.from_str("44.91")
    assert o.tax == Money.from_str("2.81")
    assert o.total == o.subtotal + o.tax
    assert o.meta == {"promo_code": "SAVE10", "discount": "4.99"}
    assert store.get_product("MUG-TI").stock == 38


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="TENOFF")
    assert o.subtotal == Money.from_str("39.90")
    assert o.tax == Money.zero()


def test_fixed_code_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "OR", now=NOON, code="TENOFF")
    assert o.subtotal == Money.zero()
    assert o.total == Money.zero()


def test_unknown_code_rejected_without_taking_stock(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40


def test_expired_code_rejected(store):
    # FIVEOFF expired 2026-12-31
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")


def test_expiry_uses_shop_timezone(store):
    # SAVE10 expires 2027-03-31 in SHOP_TZ (America/New_York).
    # 23:30 on the 31st New York time is 03:30 UTC on the 1st, and still valid.
    late = datetime(2027, 4, 1, 3, 30, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=late, code="SAVE10")
    assert o.meta["promo_code"] == "SAVE10"


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.subtotal == Money.from_str("49.90")
    assert o.meta == {}
    assert "promo_code" not in o.meta


def test_code_does_not_change_event_payload(store):
    from shopkit import events
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert events.named("order.placed")[0]["total"] == o.total.plain()
