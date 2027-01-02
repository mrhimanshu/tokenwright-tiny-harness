from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_money_basics():
    assert Money.from_str("1.005") == Money(101)
    assert str(Money(1234)) == "$12.34"
    assert Money(1000).times_rate("0.08875") == Money(89)


def test_place_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.subtotal == Money.from_str("49.90")
    assert o.total == o.subtotal + o.tax
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.placed")[0]["order_id"] == o.id


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_percent_code_taxed_after_discount(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.meta["discount"] == Money(499)
    assert o.tax == Money(281)  # 44.91 * 6.25%, not 49.90
    assert o.total == Money(4772)
    assert o.total == Money(4491) + o.tax


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="TENOFF")
    assert o.tax == Money(249)
    assert o.total == Money(4239)


def test_code_is_case_and_space_insensitive(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="  save10 ")
    assert o.meta["promo_code"] == "SAVE10"


def test_discount_never_below_zero(store, monkeypatch):
    from shopkit import config
    monkeypatch.setitem(config.DISCOUNTS, "BIG", {"kind": "fixed", "value": "100.00", "expires": "2027-12-31"})
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="BIG")
    assert o.subtotal == Money(399)
    assert o.tax == Money(0)
    assert o.total == Money(0)


def test_config_read_at_call_time(store, monkeypatch):
    from shopkit import config
    monkeypatch.setitem(config.DISCOUNTS, "NEWCODE", {"kind": "percent", "value": "50", "expires": "2027-12-31"})
    o = place_order(store, "c1", {"SOCK-W": 2}, "OR", now=NOON, code="NEWCODE")
    assert o.total == Money(1349)


def test_unknown_and_expired_codes_change_nothing(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    # FIVEOFF expired 2026-12-31; the order is dated 2027-01-14
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.named("order.placed") == []


def test_expiry_uses_shop_date(store):
    # 2027-03-31 03:00 UTC is still 2027-03-30 in New York: SAVE10 (expires 2027-03-31) is valid
    place_order(store, "c1", {"MUG-TI": 1}, "TX", now=datetime(2027, 3, 31, 3, 0, tzinfo=timezone.utc), code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "TX", now=datetime(2027, 4, 1, 12, 0, tzinfo=timezone.utc), code="SAVE10")


def test_welcome15_first_order_only(store):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="WELCOME15")
    assert store.get_product("MUG-TI").stock == 40


def test_welcome15_for_new_customer(store):
    o = place_order(store, "c2", {"MUG-TI": 2}, "TX", now=NOON, code="WELCOME15")
    assert o.meta["discount"] == Money(749)
    assert o.tax == Money(265)
    assert o.total == Money(4506)


def test_receipt_matches_promo_order(store):
    from shopkit.receipt import render_receipt
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    text = render_receipt(o)
    assert "Promo SAVE10  -$4.99" in text
    assert "Tax (TX 6.2500%)  $2.81" in text
    assert f"Total  {o.total}" in text


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
