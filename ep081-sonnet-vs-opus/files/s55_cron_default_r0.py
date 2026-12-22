import datetime

_RANGES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]


def _parse_num(s: str) -> int:
    if not s or not (s.isascii() and s.isdigit()):
        raise ValueError(f"invalid number: {s!r}")
    return int(s)


def _parse_field(field: str, lo: int, hi: int) -> set:
    result = set()
    if field == "":
        raise ValueError("empty field")
    for item in field.split(","):
        if item == "":
            raise ValueError("empty item")
        step = None
        base = item
        if "/" in item:
            base, step_s = item.split("/", 1)
            step = _parse_num(step_s)
            if step < 1:
                raise ValueError("step must be >= 1")
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            start, end = _parse_num(a), _parse_num(b)
            if start > end:
                raise ValueError("range start > end")
        else:
            start = _parse_num(base)
            end = hi if step is not None else start
        if start < lo or end > hi or start > hi or end < lo:
            raise ValueError("value out of range")
        result.update(range(start, end + 1, step or 1))
    return result


def next_fire(expr: str, after: datetime.datetime):
    parts = expr.split(" ")
    if len(parts) != 5:
        raise ValueError("expected 5 fields")
    sets = [_parse_field(p, lo, hi) for p, (lo, hi) in zip(parts, _RANGES)]
    minutes = sorted(sets[0])
    hours = sorted(sets[1])
    doms = sets[2]
    months = sets[3]
    dows = {d % 7 for d in sets[4]}
    dom_star = parts[2].startswith("*")
    dow_star = parts[4].startswith("*")

    try:
        limit = after + datetime.timedelta(days=3000)
        t = after.replace(second=0, microsecond=0) + datetime.timedelta(minutes=1)
        start_date = t.date()
        for i in range(0, 3003):
            day = start_date + datetime.timedelta(days=i)
            if day.month not in months:
                continue
            dom_ok = day.day in doms
            dow_ok = ((day.weekday() + 1) % 7) in dows
            if dom_star or dow_star:
                ok = dom_ok and dow_ok
            else:
                ok = dom_ok or dow_ok
            if not ok:
                continue
            found = None
            if i == 0:
                for h in hours:
                    if h < t.hour:
                        continue
                    if h == t.hour:
                        for m in minutes:
                            if m >= t.minute:
                                found = (h, m)
                                break
                    else:
                        found = (h, minutes[0])
                    if found:
                        break
            else:
                found = (hours[0], minutes[0])
            if found:
                res = datetime.datetime(day.year, day.month, day.day, found[0], found[1])
                if res > limit:
                    return None
                return res
        return None
    except OverflowError:
        return None
