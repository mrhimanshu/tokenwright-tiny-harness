import datetime

_RANGES = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
_MAX_DAYS = 3000


def _number(text: str) -> int:
    if not (text.isascii() and text.isdigit()):
        raise ValueError(f"invalid number in cron expression: {text!r}")
    return int(text)


def _parse_field(field: str, lo: int, hi: int) -> set[int]:
    values: set[int] = set()
    for item in field.split(","):
        base, slash, step_text = item.partition("/")
        step = _number(step_text) if slash else 1
        if step < 1:
            raise ValueError(f"step must be >= 1: {item!r}")
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, _, b = base.partition("-")
            start, end = _number(a), _number(b)
        else:
            start = _number(base)
            end = hi if slash else start
        if not lo <= start <= end <= hi:
            raise ValueError(f"value out of range: {item!r}")
        values.update(range(start, end + 1, step))
    return values


def next_fire(expr: str, after: datetime.datetime) -> datetime.datetime | None:
    fields = expr.split(" ")
    if len(fields) != 5:
        raise ValueError("cron expression must have exactly 5 fields")

    minutes, hours, doms, months, dows = (
        _parse_field(f, lo, hi) for f, (lo, hi) in zip(fields, _RANGES)
    )
    dows = {d % 7 for d in dows}  # 7 is also Sunday
    need_both = fields[2].startswith("*") or fields[4].startswith("*")

    times = [(h, m) for h in sorted(hours) for m in sorted(minutes)]
    after_time = (after.hour, after.minute)
    limit = datetime.timedelta(days=_MAX_DAYS)

    first = after.toordinal()
    last = min(first + _MAX_DAYS, datetime.date.max.toordinal())

    for ordinal in range(first, last + 1):
        day = datetime.date.fromordinal(ordinal)
        if day.month not in months:
            continue
        dom_ok = day.day in doms
        dow_ok = day.isoweekday() % 7 in dows
        if need_both:
            matches = dom_ok and dow_ok
        else:
            matches = dom_ok or dow_ok
        if not matches:
            continue

        if ordinal == first:
            # Results have zero seconds, so a strictly later minute is needed.
            chosen = next((t for t in times if t > after_time), None)
            if chosen is None:
                continue
        else:
            chosen = times[0]

        result = datetime.datetime(
            day.year, day.month, day.day, chosen[0], chosen[1]
        )
        return result if result - after <= limit else None

    return None
