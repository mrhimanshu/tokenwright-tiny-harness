FISCAL_START_MONTH = 2   # fiscal year starts in February


def fiscal_week(d):
    """Week number within the fiscal year (1-based)."""
    offsets = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    day_of_fiscal = offsets[d.month - FISCAL_START_MONTH] + d.day
    if d.month < FISCAL_START_MONTH:
        day_of_fiscal += 365
    week = day_of_fiscal // 7 + 1
    return WEEK_LABELS[week]


WEEK_LABELS = {i: f"FW{i:02d}" for i in range(1, 53)}
