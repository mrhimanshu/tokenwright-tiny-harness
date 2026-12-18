from datetime import date as D
from workdays.cal import Calendar
XMAS = Calendar([D(2027, 12, 25), D(2027, 1, 1), D(2026, 12, 25)])   # 25 Dec 2027 = Sat, 1 Jan 2027 = Fri, 25 Dec 2026 = Fri

def test_h_sat_observed_friday(): assert not XMAS.is_business_day(D(2027, 12, 24))
def test_h_sat_monday_open(): assert XMAS.is_business_day(D(2027, 12, 27))
def test_h_sun_observed_monday(): c = Calendar([D(2028, 1, 2)]); assert not c.is_business_day(D(2028, 1, 3))
def test_h_add_back(): assert Calendar().add_business_days(D(2026, 12, 14), -1) == D(2026, 12, 11)
def test_h_add_zero_weekend(): assert Calendar().add_business_days(D(2026, 12, 12), 0) == D(2026, 12, 14)
def test_h_add_zero_bday(): assert Calendar().add_business_days(D(2026, 12, 9), 0) == D(2026, 12, 9)
def test_h_add_holiday(): assert XMAS.add_business_days(D(2026, 12, 24), 1) == D(2026, 12, 28)
def test_h_between_half_open(): assert Calendar().business_days_between(D(2026, 12, 7), D(2026, 12, 8)) == 1
def test_h_between_same(): assert Calendar().business_days_between(D(2026, 12, 7), D(2026, 12, 7)) == 0
def test_h_between_neg(): assert Calendar().business_days_between(D(2026, 12, 14), D(2026, 12, 7)) == -5
def test_h_between_holiday(): assert XMAS.business_days_between(D(2026, 12, 21), D(2026, 12, 28)) == 4
def test_h_modfol_same_month(): assert Calendar().modified_following(D(2026, 12, 12)) == D(2026, 12, 14)
def test_h_modfol_month_end(): assert Calendar().modified_following(D(2027, 1, 31)) == D(2027, 1, 29)
def test_h_modfol_bday(): assert Calendar().modified_following(D(2026, 12, 9)) == D(2026, 12, 9)
