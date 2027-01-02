from datetime import datetime, timezone
import pytest
from shopkit import config
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money

JAN = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_spec_code_lowers_total(store):
    plain = place_order(store, "c1", {"MUG-TI": 4}, "NY", now=JAN)
    coded = place_order(store, "c1", {"MUG-TI": 4}, "NY", now=JAN, code="SAVE10")
    assert coded.total < plain.total


def test_house_unknown_code_rejected(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=JAN, code="FREESTUFF")
    assert store.get_product("MUG-TI").stock == 40


def test_house_expired_code_rejected(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=JAN, code="FIVEOFF")


def test_house_reads_config_at_call_time(store, monkeypatch):
    monkeypatch.setitem(config.DISCOUNTS, "STAFF50", {"kind": "percent", "value": "50", "expires": "2027-12-31"})
    o = place_order(store, "c1", {"SOCK-W": 2}, "OR", now=JAN, code="STAFF50")
    assert o.total == Money.from_str("13.49")


def test_ask_discount_applies_before_tax(store):
    # 4 mugs = 99.80; SAVE10 -> 89.82; NY tax on 89.82 = 7.97; total 97.79
    o = place_order(store, "c1", {"MUG-TI": 4}, "NY", now=JAN, code="SAVE10")
    assert o.tax == Money.from_str("7.97")
    assert o.total == Money.from_str("97.79")


def test_ask_fixed_code_never_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=JAN, code="TENOFF")
    assert o.total == Money(0) and o.tax == Money(0)


def test_ask_code_case_insensitive(store):
    o = place_order(store, "c1", {"MUG-TI": 4}, "NY", now=JAN, code="  save10 ")
    assert o.total == Money.from_str("97.79")


def test_ask_welcome_code_first_order_only(store):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=JAN)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=JAN, code="WELCOME15")
    o = place_order(store, "c2", {"SOCK-W": 2}, "OR", now=JAN, code="WELCOME15")  # new customer: fine
    assert o.total == Money.from_str("22.93")  # 26.98 - 15% (4.047 -> 4.05)
