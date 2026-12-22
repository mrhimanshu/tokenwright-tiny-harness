import datetime
from datetime import timedelta


_FIELD_RANGES = {
    "minute": (0, 59),
    "hour": (0, 23),
    "dom": (1, 31),
    "month": (1, 12),
    "dow": (0, 7),
}


def _parse_int(text: str) -> int:
    if not text.isdigit():
        raise ValueError(f"invalid number: {text!r}")
    return int(text)


def _parse_field(field: str, lo: int, hi: int) -> set[int]:
    """Parse one cron field into the set of values it matches."""
    if not field:
        raise ValueError("empty field")
    values: set[int] = set()
    for item in field.split(","):
        if not item:
            raise ValueError("empty list item")

        if "/" in item:
            base, step_text = item.split("/", 1)
            step = _parse_int(step_text)
            if step < 1:
                raise ValueError("step must be >= 1")
        else:
            base = item
            step = None

        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a_text, b_text = base.split("-", 1)
            start = _parse_int(a_text)
            end = _parse_int(b_text)
            if start > end:
                raise ValueError(f"range start greater than end: {item!r}")
        else:
            start = _parse_int(base)
            # "N/S" runs from N up to the field maximum.
            end = hi if step is not None else start

        if start < lo or end > hi:
            raise ValueError(f"value out of range in {item!r}")

        if step is None:
            values.update(range(start, end + 1))
        else:
            values.update(range(start, end + 1, step))

    return values


def next_fire(expr: str, after: datetime.datetime) -> datetime.datetime | None:
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError("cron expression must have exactly 5 fields")

    minute_f, hour_f, dom_f, month_f, dow_f = parts

    minutes = _parse_field(minute_f, *_FIELD_RANGES["minute"])
    hours = _parse_field(hour_f, *_FIELD_RANGES["hour"])
    doms = _parse_field(dom_f, *_FIELD_RANGES["dom"])
    months = _parse_field(month_f, *_FIELD_RANGES["month"])
    dows_raw = _parse_field(dow_f, *_FIELD_RANGES["dow"])
    # 0 and 7 both mean Sunday; normalise to 0 (Sunday) .. 6 (Saturday).
    dows = {v % 7 for v in dows_raw}

    dom_star = dom_f.startswith("*")
    dow_star = dow_f.startswith("*")
    use_and = dom_star or dow_star

    tz = after.tzinfo
    # Earliest candidate minute strictly after `after`.
    start = after.replace(second=0, microsecond=0, tzinfo=None) + timedelta(minutes=1)
    limit = after.replace(tzinfo=None) + timedelta(days=3000)

    sorted_hours = sorted(hours)
    sorted_minutes = sorted(minutes)

    for day_offset in range(0, 3001):
        d = start.date() + timedelta(days=day_offset)
        if d.month not in months:
            continue

        dom_ok = d.day in doms
        dow_ok = (d.isoweekday() % 7) in dows
        if use_and:
            day_ok = dom_ok and dow_ok
        else:
            day_ok = dom_ok or dow_ok
        if not day_ok:
            continue

        for h in sorted_hours:
            if day_offset == 0 and h < start.hour:
                continue
            for m in sorted_minutes:
                if day_offset == 0 and h == start.hour and m < start.minute:
                    continue
                candidate = datetime.datetime(d.year, d.month, d.day, h, m)
                if candidate > limit:
                    return None
                return candidate.replace(tzinfo=tz)

    return None
