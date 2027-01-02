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


def test_reports_use_shop_local_date(store, monkeypatch):
    from shopkit import config
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    # 21:00 NY on 31 Jan 2027 is 02:00 UTC on 1 Feb -> must count in January, not February.
    late = datetime(2027, 2, 1, 2, 0, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=late)
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
    assert daily_sales(store, date(2027, 2, 1)) == (0, daily_sales(store, date(2027, 2, 1))[1])
    assert monthly_sales(store, 2027, 1)[0] == 1
    assert monthly_sales(store, 2027, 2)[0] == 0


def test_reports_dst_offset(store, monkeypatch):
    from shopkit import config
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    # 23:30 EDT on 10 Jul 2027 = 03:30 UTC on 11 Jul -> belongs to 10 Jul locally.
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(2027, 7, 11, 3, 30, tzinfo=timezone.utc))
    # US DST starts 14 Mar 2027 at 07:00 UTC. 04:30 UTC that day is still EST -> 23:30 on 13 Mar.
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(2027, 3, 14, 4, 30, tzinfo=timezone.utc))
    # 12:00 UTC on 14 Mar is 08:00 EDT -> 14 Mar.
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(2027, 3, 14, 12, 0, tzinfo=timezone.utc))
    assert daily_sales(store, date(2027, 7, 10))[0] == 1
    assert daily_sales(store, date(2027, 3, 13))[0] == 1
    assert daily_sales(store, date(2027, 3, 14))[0] == 1


def test_reports_follow_config_tz(store, monkeypatch):
    from shopkit import config
    # 02:00 UTC on 1 Feb is still 31 Jan in New York but 1 Feb in UTC.
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(2027, 2, 1, 2, 0, tzinfo=timezone.utc))
    monkeypatch.setattr(config, "SHOP_TZ", "UTC")
    assert daily_sales(store, date(2027, 2, 1))[0] == 1
    assert daily_sales(store, date(2027, 1, 31))[0] == 0
