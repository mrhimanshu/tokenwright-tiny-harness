from datetime import date, datetime, timezone

import pytest

from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales


@pytest.mark.parametrize("placed_utc, shop_day", [
    # winter (UTC-5), either side of New York midnight
    (datetime(2027, 1, 15, 4, 59), date(2027, 1, 14)),
    (datetime(2027, 1, 15, 5, 0), date(2027, 1, 15)),
    # summer (UTC-4)
    (datetime(2027, 7, 15, 3, 59), date(2027, 7, 14)),
    (datetime(2027, 7, 15, 4, 0), date(2027, 7, 15)),
    # month and year boundary
    (datetime(2027, 1, 1, 2, 0), date(2026, 12, 31)),
])
def test_reports_use_shop_day(store, placed_utc, shop_day):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=placed_utc.replace(tzinfo=timezone.utc))
    assert daily_sales(store, shop_day) == (1, o.total)
    assert monthly_sales(store, shop_day.year, shop_day.month) == (1, o.total)
    utc_day = placed_utc.date()
    if utc_day != shop_day:
        assert daily_sales(store, utc_day) == (0, Money(0))
    if (utc_day.year, utc_day.month) != (shop_day.year, shop_day.month):
        assert monthly_sales(store, utc_day.year, utc_day.month) == (0, Money(0))
