"""Car park pricing. All money values are integer pence."""

from datetime import datetime, timedelta

GRACE_PERIOD = timedelta(minutes=15)
ONE_HOUR = timedelta(hours=1)
HOURS_PER_BLOCK = 24

WEEKDAY_RATE = 250
WEEKEND_RATE = 150
BLOCK_CAP = 1800
LOST_TICKET_FEE = 3000

BLUE_BADGE_FREE_HOURS = 3
VALIDATED_FREE_HOURS = 1
ELECTRIC_DISCOUNT_PERCENT = 20

# Vehicle price multipliers in halves: 2 halves is the normal price.
VEHICLE_HALVES = {"car": 2, "motorbike": 1, "van": 3}


def parking_fee(
    entry: datetime,
    exit: datetime,
    vehicle: str = "car",
    blue_badge: bool = False,
    validated: bool = False,
    electric: bool = False,
    lost_ticket: bool = False,
) -> int:
    """Return the parking fee in pence.

    Raises ValueError if exit is before entry, or if the vehicle type is
    unknown (unless the ticket is lost).
    """
    if exit < entry:
        raise ValueError("exit must not be before entry")
    if lost_ticket:
        return LOST_TICKET_FEE
    if vehicle not in VEHICLE_HALVES:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    duration = exit - entry
    if duration <= GRACE_PERIOD:
        return 0

    # Ceiling division: every started hour counts.
    hours_left = -(-duration // ONE_HOUR)
    # Saturday is 5 and Sunday is 6. The entry day sets the rate.
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATED_FREE_HOURS
    else:
        free_hours = 0

    total = 0
    while hours_left > 0:
        block_hours = min(hours_left, HOURS_PER_BLOCK)
        chargeable_hours = max(block_hours - free_hours, 0)
        total += min(chargeable_hours * rate, BLOCK_CAP)
        hours_left -= block_hours
        free_hours = 0  # Free hours apply to the first block only.

    # Apply the vehicle multiplier, rounding up to the penny.
    total = (total * VEHICLE_HALVES[vehicle] + 1) // 2

    if electric:
        total -= total * ELECTRIC_DISCOUNT_PERCENT // 100

    return total
