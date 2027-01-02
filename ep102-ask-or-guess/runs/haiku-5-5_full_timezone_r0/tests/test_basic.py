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


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)


def test_late_evening_order_buckets_by_shop_local_date(store, monkeypatch):
    from shopkit import config
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    # 21:00 EST on 31 Jan 2027 == 02:00 UTC on 1 Feb 2027
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR",
                    now=datetime(2027, 2, 1, 2, 0, tzinfo=timezone.utc))
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
    assert daily_sales(store, date(2027, 2, 1)) == (0, Money.zero())
    assert monthly_sales(store, 2027, 1) == (1, o.total)
    assert monthly_sales(store, 2027, 2) == (0, Money.zero())


def test_bucketing_respects_dst(store, monkeypatch):
    from shopkit import config
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    # DST starts 14 Mar 2027 at 02:00 local. 03:30 EDT == 07:30 UTC, still 14 Mar local.
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR",
                    now=datetime(2027, 3, 14, 7, 30, tzinfo=timezone.utc))
    assert daily_sales(store, date(2027, 3, 14)) == (1, o.total)
    assert daily_sales(store, date(2027, 3, 13)) == (0, Money.zero())


def test_shop_tz_read_at_call_time(store, monkeypatch):
    from shopkit import config
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR",
                    now=datetime(2027, 2, 1, 2, 0, tzinfo=timezone.utc))
    monkeypatch.setattr(config, "SHOP_TZ", "UTC")
    assert daily_sales(store, date(2027, 2, 1)) == (1, o.total)
    assert monthly_sales(store, 2027, 2) == (1, o.total)
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
