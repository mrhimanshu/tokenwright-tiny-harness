from datetime import date, timedelta

def add_business_days(start: str, n: int, holidays: list) -> str:
    """
    Calculates the date n business days after a given start date.

    Business days are Monday-Friday and are not holidays.

    Args:
        start: The starting ISO date ("YYYY-MM-DD").
        n: The number of business days to move (positive for forward, negative for backward).
        holidays: A list of ISO date strings representing holidays.

    Returns:
        The resulting ISO date string ("YYYY-MM-DD").
    """
    try:
        current_date = date.fromisoformat(start)
    except ValueError:
        raise ValueError("Start date must be in ISO format 'YYYY-MM-DD'")

    holiday_set = {date.fromisoformat(h) for h in holidays}

    def is_business_day(d: date) -> bool:
        """Checks if a given date is a business day (Mon-Fri and not a holiday)."""
        # Monday is 0 and Sunday is 6
        is_weekend = d.weekday() >= 5
        return not is_weekend and d not in holiday_set

    if n == 0:
        # Special case: n=0
        if is_business_day(current_date):
            return current_date.isoformat()
        else:
            # Find the next business day after the start date
            next_date = current_date
            while True:
                next_date += timedelta(days=1)
                if is_business_day(next_date):
                    return next_date.isoformat()

    # Standard case (n > 0 or n < 0)
    remaining_days = abs(n)
    
    if n > 0:
        # Moving forward: start checking from the day AFTER 'start'
        current_date += timedelta(days=1)
        while remaining_days > 0:
            if is_business_day(current_date):
                remaining_days -= 1
            current_date += timedelta(days=1)
    
    else: # n < 0 (Moving backward)
        # Moving backward: start checking from the day BEFORE 'start'
        current_date -= timedelta(days=1)
        while remaining_days > 0:
            if is_business_day(current_date):
                remaining_days -= 1
            current_date -= timedelta(days=1)

    return current_date.isoformat()

