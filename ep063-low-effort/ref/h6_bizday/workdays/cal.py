"""Business-day calendar. Weekends are Saturday and Sunday.

Holidays: a holiday that falls on a Saturday is OBSERVED on the Friday before; one on a Sunday is observed
on the Monday after. Observed days are non-business days (the original weekend day already is).

is_business_day(d)
add_business_days(d, n): move n business days forward (n < 0: backward). n == 0 returns d if it is a business
  day, otherwise the next business day. The start day itself is never counted.
business_days_between(a, b): number of business days d with a <= d < b (half-open). If b < a, return the
  NEGATIVE of business_days_between(b, a).
modified_following(d): d if it is a business day; else the next business day, unless that is in a different
  month, in which case the previous business day."""
from datetime import date, timedelta


class Calendar:
    def __init__(self, holidays=()):
        self.holidays = set(holidays)
        self.observed = set()
        for h in self.holidays:
            if h.weekday() == 5:
                self.observed.add(h - timedelta(days=1))
            elif h.weekday() == 6:
                self.observed.add(h + timedelta(days=1))
            else:
                self.observed.add(h)

    def is_business_day(self, d):
        return d.weekday() < 5 and d not in self.observed

    def add_business_days(self, d, n):
        if n == 0:
            while not self.is_business_day(d):
                d += timedelta(days=1)
            return d
        step = 1 if n > 0 else -1
        left = abs(n)
        while left > 0:
            d += timedelta(days=step)
            if self.is_business_day(d):
                left -= 1
        return d

    def business_days_between(self, a, b):
        if b < a:
            return -self.business_days_between(b, a)
        count, d = 0, a
        while d < b:
            if self.is_business_day(d):
                count += 1
            d += timedelta(days=1)
        return count

    def modified_following(self, d):
        nxt = d
        while not self.is_business_day(nxt):
            nxt += timedelta(days=1)
        if nxt.month != d.month:
            nxt = d
            while not self.is_business_day(nxt):
                nxt -= timedelta(days=1)
        return nxt
