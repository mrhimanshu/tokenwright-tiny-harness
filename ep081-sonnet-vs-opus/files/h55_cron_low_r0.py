import datetime

_MAX_DAYS = 3000


def _parse_field(text: str, lo: int, hi: int) -> set:
    """Parse one cron field into the set of integer values it allows."""
    if not text:
        raise ValueError("empty cron field")
    values = set()
    for item in text.split(","):
        if item == "":
            raise ValueError("empty cron item")
        if "/" in item:
            base, step_s = item.split("/", 1)
            step = int(step_s)
            if step < 1:
                raise ValueError("step must be >= 1")
            has_step = True
        else:
            base = item
            step = 1
            has_step = False

        if base == "*":
            a, b = lo, hi
        elif "-" in base:
            a_s, b_s = base.split("-", 1)
            a, b = int(a_s), int(b_s)
        else:
            a = int(base)
            # "N/S" means N, N+S, ... up to the field maximum
            b = hi if has_step else a

        if not (lo <= a <= b <= hi):
            raise ValueError(f"value out of range in item {item!r}")
        values.update(range(a, b + 1, step))
    return values


def next_fire(expr: str, after: datetime.datetime):
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError("cron expression must have 5 fields")
    f_min, f_hour, f_dom, f_month, f_dow = fields

    minutes = sorted(_parse_field(f_min, 0, 59))
    hours = sorted(_parse_field(f_hour, 0, 23))
    doms = _parse_field(f_dom, 1, 31)
    months = _parse_field(f_month, 1, 12)
    dows = {v % 7 for v in _parse_field(f_dow, 0, 7)}  # 7 -> 0 (Sunday)

    dom_star = f_dom.startswith("*")
    dow_star = f_dow.startswith("*")
    both_required = dom_star or dow_star

    end = after + datetime.timedelta(days=_MAX_DAYS)
    end_date = end.date()

    d = after.date()
    one_day = datetime.timedelta(days=1)
    while d <= end_date:
        if d.month in months:
            dom_ok = d.day in doms
            dow_ok = (d.isoweekday() % 7) in dows
            if both_required:
                day_ok = dom_ok and dow_ok
            else:
                day_ok = dom_ok or dow_ok
            if day_ok:
                for h in hours:
                    for mi in minutes:
                        c = datetime.datetime(d.year, d.month, d.day, h, mi, 0, 0)
                        if c <= after:
                            continue
                        if c > end:
                            return None
                        return c
        d += one_day
    return None
