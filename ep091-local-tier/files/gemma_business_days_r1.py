from datetime import date, timedelta

def add_business_days(start: str, n: int, holidays: list) -> str:
    """
    Calculates the date that is n business days after the start date.
    Business days are Monday-Friday that are not in the holidays list.

    :param start: ISO date string "YYYY-MM-DD"
    :param n: Number of business days (can be negative).
    :param holidays: List of ISO date strings representing holidays.
    :return: The resulting date as an ISO ISO date string "YYYY-MM-DD".
    """
    
    def is_business_day(d: date, holiday_set: set) -> bool:
        # Weekday check: Monday (0) through Friday (4). Saturday=5, Sunday=6.
        if d.weekday() >= 5:
            return False
        # Holiday check
        return d not in holiday_set

    start_date = date.fromisoformat(start)
    holiday_set = {date.fromisoformat(h) for h in holidays}

    # --- Case n == 0 ---
    # Return start date if it's a business day, otherwise return the next business day.
    if n == 0:
        current = start_date
        if is_business_day(current, holiday_set):
            return current.isoformat()
        else:
            # Move forward until a business day is found
            while not is_business_day(current, holiday_set):
                current += timedelta(days=1)
            return current.isoformat()

    # --- Case n > 0 (Forward search) ---
    elif n > 0:
        count = 0
        # We start checking from the day after the start date
        current = start_date + timedelta(days=1)
        while count < n:
            if is_business_day(current, holiday_set):
                count += 1
            current += timedelta(days=1)
        return current.isoformat()

    # --- Case n < 0 (Backward search) ---
    else:
        count = 0
        # We start checking from the day before the start date
        current = start_date - timedelta(days=1)
        
        # We decrement count until it reaches n (e.g., n=-1 means stop when count=-1)
        while count > n:
            if is_business_day(current, holiday_set):
                count -= 1
            current -= timedelta(days=1)
        return current.isoformat()
