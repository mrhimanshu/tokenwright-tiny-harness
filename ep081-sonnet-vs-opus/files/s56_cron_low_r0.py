"""Next fire time for 5-field cron expressions."""

import datetime

_BOUNDS = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
_HORIZON = datetime.timedelta(days=3000)


def _parse_field(field: str, low: int, high: int) -> set[int]:
    values: set[int] = set()
    for item in field.split(","):
        base, slash, step_text = item.partition("/")
        step = int(step_text) if slash else 1
        if base == "*":
            start, end = low, high
        elif "-" in base:
            first, last = base.split("-")
            start, end = int(first), int(last)
        else:
            start = int(base)
            end = high if slash else start
        if step < 1 or not low <= start <= end <= high:
            raise ValueError(f"invalid cron item: {item!r}")
        values.update(range(start, end + 1, step))
    return values


def next_fire(expr: str, after: datetime.datetime) -> datetime.datetime | None:
    """Return the earliest matching datetime strictly after `after`, or None.

    Only matches no more than 3000 days after `after` are returned.
    """
    fields = expr.split(" ")
    if len(fields) != 5:
        raise ValueError("expected 5 space-separated fields")

    minutes, hours, days, months, weekdays = (
        _parse_field(field, low, high)
        for field, (low, high) in zip(fields, _BOUNDS)
    )
    minutes_sorted = sorted(minutes)
    hours_sorted = sorted(hours)
    weekdays = {value % 7 for value in weekdays}  # 0 and 7 are both Sunday
    require_both = fields[2].startswith("*") or fields[4].startswith("*")

    first_ordinal = after.toordinal()
    last_ordinal = min(first_ordinal + _HORIZON.days, datetime.date.max.toordinal())

    for ordinal in range(first_ordinal, last_ordinal + 1):
        date = datetime.date.fromordinal(ordinal)
        if date.month not in months:
            continue

        day_matches = date.day in days
        weekday_matches = date.isoweekday() % 7 in weekdays
        if require_both:
            matches = day_matches and weekday_matches
        else:
            matches = day_matches or weekday_matches
        if not matches:
            continue

        is_first_day = ordinal == first_ordinal
        for hour in hours_sorted:
            if is_first_day and hour < after.hour:
                continue
            for minute in minutes_sorted:
                # A candidate has zero seconds, so the current minute is never
                # strictly after `after`.
                if is_first_day and (hour, minute) <= (after.hour, after.minute):
                    continue
                candidate = datetime.datetime(
                    date.year, date.month, date.day, hour, minute
                )
                if candidate - after > _HORIZON:
                    return None
                return candidate

    return None
