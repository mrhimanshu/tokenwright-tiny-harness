from datetime import date, timedelta


def add_business_days(start: str, n: int, holidays: list) -> str:
    """
    Return the ISO date that is n business days after `start`.

    Business days are Monday-Friday that are not in `holidays`.
    - n > 0: the n-th business day strictly after start.
    - n < 0: the |n|-th business day strictly before start.
    - n == 0: start if it is a business day, otherwise the next business day after it.
    """
    holiday_set = set()
    for h in holidays:
        if isinstance(h, date):
            holiday_set.add(h)
        else:
            holiday_set.add(date.fromisoformat(h))

    def is_business(d: date) -> bool:
        return d.weekday() < 5 and d not in holiday_set

    d = date.fromisoformat(start)

    if n == 0:
        while not is_business(d):
            d += timedelta(days=1)
    elif n > 0:
        count = 0
        while count < n:
            d += timedelta(days=1)
            if is_business(d):
                count += 1
    else:
        count = 0
        target = -n
        while count < target:
            d -= timedelta(days=1)
            if is_business(d):
                count += 1

    return d.isoformat()
