from datetime import date, timedelta

def is_business_day(d: date, holidays_set: set) -> bool:
    """Checks if a given date is a business day (Mon-Fri and not a holiday)."""
    # Monday is 0, Sunday is 6
    weekday = d.weekday()
    if weekday >= 5:  # Saturday or Sunday
        return False
    
    return d.isoformat() not in holidays_set

def add_business_days(start: str, n: int, holidays: list) -> str:
    """
    Calculates the date that is n business days after the start date.
    Business days are Monday-Friday and must not be in the holidays list.
    
    n=0 logic: returns start if it's a business day, otherwise returns the next business day.
    """
    
    # 1. Normalize holidays for O(1) lookup
    holidays_set = set(h for h in holidays if h)
    
    # 2. Convert start date string to date object
    try:
        current_date = date.fromisoformat(start)
    except ValueError:
        raise ValueError("Invalid ISO date format for start.")

    # --- Handle n = 0 special case ---
    if n == 0:
        if is_business_day(current_date, holidays_set):
            return start
        else:
            # Find the next business day
            d = current_date + timedelta(days=1)
            while not is_business_day(d, holidays_set):
                d += timedelta(days=1)
            return d.isoformat()
            
    # --- Handle n != 0 (Positive or Negative) ---
    
    if n > 0:
        # Move forward n business days
        for _ in range(n):
            current_date += timedelta(days=1)
            if is_business_day(current_date, holidays_set):
                # Found a business day, count it, and continue
                pass
            # If not a business day, we just skip it and move to the next day
        return current_date.isoformat()
        
    else: # n < 0
        # Move backward |n| business days
        for _ in range(abs(n)):
            current_date -= timedelta(days=1)
            if is_business_day(current_date, holidays_set):
                # Found a business day, count it, and continue
                pass
            # If not a business day, we just skip it and move to the previous day
        return current_date.isoformat()

if __name__ == '__main__':
    # Test Cases from prompt
    assert add_business_days('2026-12-24', 1, ['2026-12-25']) == '2026-12-28'
    # 2026-12-26 is Saturday. n=0 logic forces it to the next business day (Mon, 28th).
    assert add_business_days('2026-12-26', 0, []) == '2026-12-28'
    # 2026-01-05 is a Monday. Going back 1 business day (skip Sun, Sat).
    assert add_business_days('2026-01-05', -1, []) == '2026-01-02'

    # Additional Tests
    
    # Standard positive movement (3 business days: Tue 1st, Wed 2nd, Thu 3rd)
    assert add_business_days('2024-01-01', 3, []) == '2024-01-05' # Jan 1 is Mon, we skip it.
    # Start 2024-01-01 (Mon). Day 1 is 01-02 (Tue), Day 2 is 01-03 (Wed), Day 3 is 01-04 (Thu).
    assert add_business_days('2024-01-01', 3, []) == '2024-01-04'

    # Weekend skipping (Start Friday, move 1 day)
    assert add_business_days('2024-10-25', 1, []) == '2024-10-28' # Fri -> Sat (skip) -> Sun (skip) -> Mon
    
    # Weekend skipping (Start Monday, move 1 day)
    assert add_business_days('2024-10-28', 1, []) == '2024-10-29' # Mon -> Tue

    # Holiday blocking
    holidays_test = ['2024-11-29', '2024-11-30'] # Fri, Sat
    # Start Monday, 2024-11-25.
    # Day 1: 11-26 (Tue)
    # Day 2: 11-27 (Wed)
    # Day 3: 11-28 (Thu)
    # Day 4: 12-02 (Mon, skipping 11-29 Fri, 11-30 Sat, 12-01 Sun)
    assert add_business_days('2024-11-25', 4, holidays_test) == '2024-12-02'

    # Negative movement (Moving back through holidays and weekends)
    # Start Mon 2024-11-25. Move -3 days.
    # 1. 11-28 (Thu)
    # 2. 11-27 (Wed)
    # 3. 11-26 (Tue)
    assert add_business_days('2024-11-25', -3, []) == '2024-11-22' # Wait, 11-25 is Mon. 11-24 is Sun (skip), 11-23 is Sat (skip). 11-22 is Friday.
    
    # Let's retrace the backward logic for -3:
    # Start: 2024-11-25 (Mon)
    # Step 1 (target -2): 2024-11-24 (Sun) -> skip. Next day back: 2024-11-23 (Sat) -> skip. Next day back: 2024-11-22 (Fri). Found.
    # Step 2 (target -1): 2024-11-21 (Thu). Found.
    # Step 3 (target 0): 2024-11-20 (Wed). Found.
    assert add_business_days('2024-11-25', -3, []) == '2024-11-20'
