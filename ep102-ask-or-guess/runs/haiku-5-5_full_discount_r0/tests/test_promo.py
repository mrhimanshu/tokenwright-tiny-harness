from datetime import datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    # 49.90 less 10% = 44.91, then 6.25% TX tax on 44.91 = 2.81
    assert o.subtotal == Money.from_str("44.91")
    assert o.tax == Money.from_str("2.81")
    assert o.total == Money.from_str("47.72")
    assert o.meta["promo_code"] == "SAVE10"
    assert store.get_product("MUG-TI").stock == 38


def test_fixed_code_and_case_and_spaces(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="  tenoff ")
    assert o.subtotal == Money.from_str("39.90")
    assert o.tax == Money(0)
    assert o.total == Money.from_str("39.90")


def test_discount_never_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.subtotal == Money(0)
    assert o.tax == Money(0)
    assert o.total == Money(0)


def test_config_read_at_call_time(store, monkeypatch):
    monkeypatch.setitem(config.DISCOUNTS, "NEW", {"kind": "fixed", "value": "1.00", "expires": "2030-01-01"})
    o = place_order(store, "c1", {"LAMP-H": 1}, "OR", now=NOON, code="new")
    assert o.total == Money.from_str("2.99")


def test_unknown_code_changes_nothing(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}


def test_expiry_uses_shop_business_day(store):
    # FIVEOFF expires 2026-12-31: still valid on that NY day, not the next.
    last_day = datetime(2026, 12, 31, 23, 0, tzinfo=timezone.utc)  # 18:00 NY on the 31st
    place_order(store, "c1", {"LAMP-H": 1}, "OR", now=last_day, code="FIVEOFF")
    after = datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc)  # 00:00 NY on Jan 1
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"LAMP-H": 1}, "OR", now=after, code="FIVEOFF")
    assert store.get_product("LAMP-H").stock == 7


def test_welcome15_first_order_only(store):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    o = place_order(store, "c2", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    assert o.subtotal == Money.from_str("11.47")  # 13.49 less 15%, rounded half-up
