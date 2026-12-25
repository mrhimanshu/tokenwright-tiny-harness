from harbor.reports.periods import month_bounds
from harbor.reports.rollup import rollup


def monthly_report(month):
    start, end = month_bounds(month)
    return rollup(start, end)
