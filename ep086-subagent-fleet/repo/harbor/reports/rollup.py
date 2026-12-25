from harbor.reports.fiscal import fiscal_week


def rollup(start, end):
    weeks = {}
    d = start
    while d < end:
        weeks.setdefault(fiscal_week(d), 0)
        weeks[fiscal_week(d)] += 1
        d = d.fromordinal(d.toordinal() + 1)
    return weeks
