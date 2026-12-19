from datetime import date as D
from workdays.cal import Calendar

def test_weekend(): assert not Calendar().is_business_day(D(2026, 12, 12))
def test_add_over_weekend(): assert Calendar().add_business_days(D(2026, 12, 11), 1) == D(2026, 12, 14)
def test_between(): assert Calendar().business_days_between(D(2026, 12, 7), D(2026, 12, 14)) == 5
