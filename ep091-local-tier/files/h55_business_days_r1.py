from datetime import date, timedelta


def add_business_days(start: str, n: int, holidays: list) -> str:
    """
    Return the ISO date that is n business days after `start`.

    Business days are Monday-Friday that are not listed in `holidays`.
    - n > 0: the nth business day strictly after `start`.
    - n < 0: the |n|th business day strictly before `start`.
    - n == 0: `start` if it is a business day, otherwise the next business day after it.
    """
    holiday_set = {date.fromisoformat(h) if isinstance(h, str) else h for h in holidays}

    def is_business_day(d: date) -> bool:
        return d.weekday() < 5 and d not in holiday_set

    current = date.fromisoformat(start)

    if n == 0:
        while not is_business_day(current):
            current += timedelta(days=1)
        return current.isoformat()

    step = timedelta(days=1) if n > 0 else timedelta(days=-1)
    remaining = abs(n)
    while remaining > 0:
        current += step
        if is_business_day(current):
            remaining -= 1

    return current.isoformat()
