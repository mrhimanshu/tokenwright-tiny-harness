from datetime import datetime, timezone
import pytest
from shopkit import config
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.total == o.subtotal + o.tax
    assert o.meta == {}


def test_percent_code_applies_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money.from_str("49.90")
    assert o.meta["discount"] == "4.99"
    # tax is on 44.91 (49.90 - 4.99), TX 6.25%
    assert o.tax == Money(281)
    assert o.total == Money(4491 + 281)
    assert o.meta["promo_code"] == "SAVE10"


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="TENOFF")
    assert o.tax == Money(0)
    assert o.total == Money.from_str("39.90")


def test_fixed_code_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "OR", now=NOON, code="TENOFF")
    assert o.total == Money(0)
    assert o.tax == Money(0)


def test_stock_untouched_when_code_rejected(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40


def test_unknown_code(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, code="NOPE")


def test_expiry_inclusive_of_expiry_day(store, monkeypatch):
    # FIVEOFF expires 2026-12-31 in SHOP_TZ (America/New_York)
    last_day_late = datetime(2027, 1, 1, 3, 0, tzinfo=timezone.utc)  # Dec 31 22:00 ET
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last_day_late, code="FIVEOFF")
    assert o.meta["discount"] == "5.00"


def test_expired_code(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="FIVEOFF")


def test_welcome_only_first_order(store):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    o = place_order(store, "c2", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    assert o.meta["discount"] == "2.02"


def test_reusable_code_works_for_repeat_customer(store):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="SAVE10")
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="SAVE10")
    assert o.meta["promo_code"] == "SAVE10"
