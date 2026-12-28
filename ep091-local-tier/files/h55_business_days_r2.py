from datetime import date, timedelta


def add_business_days(start: str, n: int, holidays: list) -> str:
    """
    Return the ISO date (YYYY-MM-DD) that is n business days after `start`.

    Business days are Monday-Friday that are not listed in `holidays`
    (ISO date strings).

    - n > 0: the n-th business day strictly after start.
    - n < 0: the |n|-th business day strictly before start.
    - n == 0: start if it is a business day, otherwise the next business day after it.

    start itself is never counted among the n days, and need not be a business day.
    """
    holiday_set = {date.fromisoformat(h) for h in holidays}

    def is_business_day(d: date) -> bool:
        return d.weekday() < 5 and d not in holiday_set

    one_day = timedelta(days=1)
    d = date.fromisoformat(start)

    if n == 0:
        while not is_business_day(d):
            d += one_day
    elif n > 0:
        count = 0
        while count < n:
            d += one_day
            if is_business_day(d):
                count += 1
    else:
        count = 0
        target = -n
        while count < target:
            d -= one_day
            if is_business_day(d):
                count += 1

    return d.isoformat()
