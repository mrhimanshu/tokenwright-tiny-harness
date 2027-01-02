from datetime import date, datetime, timezone

import pytest

from shopkit.checkout import place_order
from shopkit.reports import daily_sales, monthly_sales


@pytest.mark.parametrize("utc, local_day", [
    # winter (UTC-5)
    (datetime(2027, 1, 15, 4, 59), date(2027, 1, 14)),
    (datetime(2027, 1, 15, 5, 0), date(2027, 1, 15)),
    # summer (UTC-4)
    (datetime(2027, 7, 15, 3, 59), date(2027, 7, 14)),
    (datetime(2027, 7, 15, 4, 0), date(2027, 7, 15)),
    # year boundary
    (datetime(2027, 1, 1, 2, 0), date(2026, 12, 31)),
])
def test_reports_use_shop_business_day(store, utc, local_day):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=utc.replace(tzinfo=timezone.utc))
    assert daily_sales(store, local_day) == (1, o.total)
    assert monthly_sales(store, local_day.year, local_day.month) == (1, o.total)
    if utc.date() != local_day:
        assert daily_sales(store, utc.date())[0] == 0
