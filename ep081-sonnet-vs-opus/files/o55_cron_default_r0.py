import datetime


def _parse_field(field: str, lo: int, hi: int) -> set:
    values = set()
    if field == "":
        raise ValueError("empty field")
    for item in field.split(","):
        if item == "":
            raise ValueError("empty item")
        step = None
        if "/" in item:
            base, step_s = item.split("/", 1)
            if not step_s.isdigit():
                raise ValueError("bad step")
            step = int(step_s)
            if step < 1:
                raise ValueError("bad step")
        else:
            base = item
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            if not (a.isdigit() and b.isdigit()):
                raise ValueError("bad range")
            start, end = int(a), int(b)
            if start > end:
                raise ValueError("bad range")
        else:
            if not base.isdigit():
                raise ValueError("bad value")
            start = int(base)
            end = hi if step is not None else start
        if start < lo or end > hi:
            raise ValueError("value out of range")
        values.update(range(start, end + 1, step or 1))
    return values


def next_fire(expr: str, after: datetime.datetime) -> "datetime.datetime | None":
    parts = expr.split(" ")
    if len(parts) != 5:
        raise ValueError("expected 5 fields")
    minutes = sorted(_parse_field(parts[0], 0, 59))
    hours = sorted(_parse_field(parts[1], 0, 23))
    doms = _parse_field(parts[2], 1, 31)
    months = _parse_field(parts[3], 1, 12)
    dows = {d % 7 for d in _parse_field(parts[4], 0, 7)}
    use_and = parts[2].startswith("*") or parts[4].startswith("*")

    def day_ok(d: datetime.date) -> bool:
        if d.month not in months:
            return False
        dom_m = d.day in doms
        dow_m = ((d.weekday() + 1) % 7) in dows
        return (dom_m and dow_m) if use_and else (dom_m or dow_m)

    start = after.replace(second=0, microsecond=0) + datetime.timedelta(minutes=1)
    limit = after + datetime.timedelta(days=3000)

    day = start.date()
    first = True
    while True:
        day_start = datetime.datetime(day.year, day.month, day.day)
        if day_start > limit:
            return None
        if day_ok(day):
            for h in hours:
                if first and h < start.hour:
                    continue
                for m in minutes:
                    cand = day_start.replace(hour=h, minute=m)
                    if cand < start:
                        continue
                    if cand > limit:
                        return None
                    return cand
        first = False
        day += datetime.timedelta(days=1)
