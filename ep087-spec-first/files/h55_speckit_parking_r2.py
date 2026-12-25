"""Car park fee calculation.

Public API: parking_fee(entry, exit, vehicle='car', blue_badge=False,
validated=False, electric=False, lost_ticket=False) -> int

Returns the fee in integer pence. The function is pure: it reads no clock,
locale, or time zone, and uses integer arithmetic only.

Pipeline (FR-020):
  1. exit before entry            -> ValueError
  2. lost ticket                  -> 3000 pence flat (any vehicle)
  3. vehicle validation           -> ValueError if not car/motorbike/van
  4. grace period                 -> 0 if stay <= 15 minutes
  5. rate selection               -> 150 if entry is Sat/Sun, else 250
  6. 24-hour blocks from entry    -> started hours per block
  7. free hours on first block    -> blue badge 3 h, else validation 1 h
  8. per-block cap                -> min(hours * rate, 1800) per block
  9. vehicle multiplier           -> car x1, motorbike x1/2, van x3/2, rounded up
 10. electric discount            -> 20% off, discount rounded down
"""

from datetime import datetime, timedelta

# Tariff constants. Ops rule changes are made here only.
GRACE = timedelta(minutes=15)
HOUR = timedelta(hours=1)
BLOCK = timedelta(hours=24)
BLOCK_HOURS = 24
RATE_WEEKDAY = 250          # pence per started hour, entry Monday to Friday
RATE_WEEKEND = 150          # pence per started hour, entry Saturday or Sunday
BLOCK_CAP = 1800            # maximum pence per 24-hour block
FREE_BLUE_BADGE = 3         # free hours, blue badge
FREE_VALIDATED = 1          # free hours, shop validation
LOST_TICKET_FEE = 3000      # flat pence for a lost ticket
VEHICLE_MULTIPLIER = {      # vehicle: (numerator, denominator)
    "car": (1, 1),
    "motorbike": (1, 2),
    "van": (3, 2),
}
ELECTRIC_DISCOUNT_PERCENT = 20


def _ceil_div(n: int, d: int) -> int:
    """Integer division rounded toward positive infinity (for d > 0)."""
    return -((-n) // d)


def parking_fee(entry: datetime, exit: datetime, vehicle: str = 'car',
                blue_badge: bool = False, validated: bool = False,
                electric: bool = False, lost_ticket: bool = False) -> int:
    # 1. Exit before entry is always an error, even for lost tickets.
    if exit < entry:
        raise ValueError("exit is before entry")

    # 2. Lost ticket overrides every other rule, including vehicle type.
    if lost_ticket:
        return LOST_TICKET_FEE

    # 3. Vehicle is validated before the grace check (FR-019).
    if vehicle not in VEHICLE_MULTIPLIER:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    # 4. Grace period: stays of 15 minutes or less are free.
    duration = exit - entry
    if duration <= GRACE:
        return 0

    # 5. Rate is set by the entry day for the whole stay.
    rate = RATE_WEEKEND if entry.weekday() >= 5 else RATE_WEEKDAY

    # 6. Split the stay into 24-hour blocks counted from entry.
    #    Each block's charged hours are its started hours.
    full_blocks, remainder = divmod(duration, BLOCK)
    hours = [BLOCK_HOURS] * full_blocks
    if remainder:
        hours.append(_ceil_div(remainder, HOUR))

    # 7. Free hours come off the first block only, never below zero.
    #    Blue badge wins if both concessions are set.
    if blue_badge:
        free = FREE_BLUE_BADGE
    elif validated:
        free = FREE_VALIDATED
    else:
        free = 0
    hours[0] = max(0, hours[0] - free)

    # 8. Each block is hours * rate, capped at BLOCK_CAP; blocks are summed.
    subtotal = sum(min(h * rate, BLOCK_CAP) for h in hours)

    # 9. Vehicle multiplier, rounded up to the penny.
    num, den = VEHICLE_MULTIPLIER[vehicle]
    amount = _ceil_div(subtotal * num, den)

    # 10. Electric discount: 20%, with the discount rounded down to a whole penny.
    if electric:
        amount -= (amount * ELECTRIC_DISCOUNT_PERCENT) // 100

    return int(amount)
