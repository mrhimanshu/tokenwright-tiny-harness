"""Next fire time for 5-field cron expressions."""

from __future__ import annotations

import datetime

_BOUNDS = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
_HORIZON = datetime.timedelta(days=3000)


def _parse_field(field: str, low: int, high: int) -> set[int]:
    """Expand one cron field into the set of values it allows."""
    values: set[int] = set()
    for item in field.split(","):
        base, slash, step_text = item.partition("/")
        step = int(step_text) if slash else 1
        if step < 1:
            raise ValueError(f"invalid step in {item!r}")

        if base == "*":
            start, end = low, high
        elif "-" in base:
            start_text, end_text = base.split("-", 1)
            start, end = int(start_text), int(end_text)
        else:
            start = int(base)
            end = high if slash else start

        if not low <= start <= end <= high:
            raise ValueError(f"value out of range in {item!r}")
        values.update(range(start, end + 1, step))
    return values


def next_fire(expr: str, after: datetime.datetime) -> datetime.datetime | None:
    """Return the first matching datetime strictly after `after`.

    Return None if there is no match within 3000 days after `after`.
    """
    fields = expr.split(" ")
    if len(fields) != 5:
        raise ValueError("expected 5 fields separated by single spaces")

    minutes, hours, days, months, weekdays = (
        _parse_field(field, low, high)
        for field, (low, high) in zip(fields, _BOUNDS)
    )
    # Both 0 and 7 mean Sunday.
    weekdays = {value % 7 for value in weekdays}
    require_both = fields[2].startswith("*") or fields[4].startswith("*")

    sorted_hours = sorted(hours)
    sorted_minutes = sorted(minutes)

    first = after.toordinal()
    last = min(first + _HORIZON.days, datetime.date.max.toordinal())

    for ordinal in range(first, last + 1):
        date = datetime.date.fromordinal(ordinal)
        if date.month not in months:
            continue

        day_ok = date.day in days
        weekday_ok = date.isoweekday() % 7 in weekdays
        if require_both:
            matches = day_ok and weekday_ok
        else:
            matches = day_ok or weekday_ok
        if not matches:
            continue

        for hour in sorted_hours:
            for minute in sorted_minutes:
                candidate = datetime.datetime(
                    date.year, date.month, date.day, hour, minute
                )
                if candidate > after:
                    if candidate - after > _HORIZON:
                        return None
                    return candidate

    return None
