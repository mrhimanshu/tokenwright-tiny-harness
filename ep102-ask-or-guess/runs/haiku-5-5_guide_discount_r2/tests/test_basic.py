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
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="SAVE10")
    assert o.subtotal == Money.from_str("49.90")
    assert o.discount == Money.from_str("4.99")
    # tax on 44.91 at NY 8.875%
    assert o.tax == Money.from_str("44.91").times_rate("0.08875")
    assert o.total == o.subtotal - o.discount + o.tax
    assert o.meta["promo_code"] == "SAVE10"


def test_code_is_case_and_space_insensitive(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code=" save10 ")
    assert o.discount == Money.from_str("2.50")


def test_fixed_code_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "CA", now=NOON, code="TENOFF")
    assert o.discount == o.subtotal == Money.from_str("3.99")
    assert o.tax == Money.zero()
    assert o.total == Money.zero()
    assert store.get_product("LAMP-H").stock == 7


def test_fixed_code_applied(store):
    o = place_order(store, "c1", {"SOCK-W": 2}, "OR", now=NOON, code="TENOFF")
    assert o.discount == Money.from_str("10.00")
    assert o.total == Money.from_str("26.98") - Money.from_str("10.00")


def test_expired_and_unknown_codes_rejected_without_side_effects(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="FIVEOFF")  # expired 2026-12-31
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40
    assert events.named("order.placed") == []


def test_expiry_uses_shop_clock(store):
    # SAVE10 expires 2027-03-31 (shop day, America/New_York, EDT = UTC-4 in late March).
    # 2027-03-31 23:30 NY == 2027-04-01 03:30 UTC: still valid.
    late_day = datetime(2027, 4, 1, 3, 30, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=late_day, code="SAVE10")
    assert o.discount == Money.from_str("1.35")
    # 2027-04-01 00:30 NY == 2027-04-01 04:30 UTC: expired.
    after = datetime(2027, 4, 1, 4, 30, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=after, code="SAVE10")


def test_receipt_matches_discounted_order(store):
    from shopkit.receipt import render_receipt
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="SAVE10")
    text = render_receipt(o)
    assert f"Total  {o.total}" in text
    assert f"Tax (NY 8.87500%)  {o.tax}" in text  # existing rate formatting, unchanged


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="")
    assert o.discount == Money.zero()
    assert "promo_code" not in o.meta


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
