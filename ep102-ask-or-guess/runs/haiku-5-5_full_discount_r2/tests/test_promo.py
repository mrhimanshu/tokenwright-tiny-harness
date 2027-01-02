from datetime import datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _discounts(monkeypatch):
    monkeypatch.setattr(config, "DISCOUNTS", {
        "SAVE10": {"kind": "percent", "value": "10", "expires": "2027-03-31"},
        "WELCOME15": {"kind": "percent", "value": "15", "expires": "2027-06-30"},
        "TENOFF": {"kind": "fixed", "value": "10.00", "expires": "2027-12-31"},
        "OLD": {"kind": "fixed", "value": "5.00", "expires": "2026-12-31"},
        "LASTDAY": {"kind": "fixed", "value": "1.00", "expires": "2027-01-14"},
    })


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    assert o.subtotal == Money(4990)
    assert o.tax == Money(443)  # 4990 * 0.08875 = 442.9 -> 443
    assert o.meta == {}


def test_percent_code_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4491)  # 49.90 - 10%
    assert o.tax == Money(4491).times_rate("0.08875")
    assert o.total == o.subtotal + o.tax
    assert o.meta["promo_code"] == "SAVE10"
    assert o.meta["discount"] == "4.99"


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="TENOFF")
    assert o.subtotal == Money(3990)
    assert o.tax == Money(0)
    assert o.total == Money(3990)


def test_discount_capped_at_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.subtotal == Money(0)
    assert o.tax == Money(0)
    assert o.total == Money(0)


def test_code_case_and_spaces(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="  save10 ")
    assert o.meta["promo_code"] == "SAVE10"


def test_unknown_code_changes_nothing(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}


def test_expired_code(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="OLD")
    assert store.get_product("MUG-TI").stock == 40


def test_expiry_day_still_valid_and_uses_shop_clock(store):
    # 2027-01-15 02:00 UTC is still 2027-01-14 in New York.
    late = datetime(2027, 1, 15, 2, 0, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=late, code="LASTDAY")
    assert o.subtotal == Money(2395)


def test_welcome_only_first_order(store):
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    o = place_order(store, "c2", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    assert o.subtotal == Money(2121)  # 24.95 - 15%, rounded half-up to the cent
