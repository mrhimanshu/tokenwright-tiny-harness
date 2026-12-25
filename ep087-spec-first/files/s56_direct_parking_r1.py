"""Car park pricing. All fees are integer pence."""

from datetime import datetime, timedelta

GRACE_PERIOD = timedelta(minutes=15)
HOUR = timedelta(hours=1)
BLOCK = timedelta(hours=24)

WEEKDAY_RATE = 250
WEEKEND_RATE = 150  # applies to the whole stay if entry is on Sat/Sun
BLOCK_CAP = 1800
LOST_TICKET_FEE = 3000

BLUE_BADGE_FREE_HOURS = 3
VALIDATION_FREE_HOURS = 1
ELECTRIC_DISCOUNT_PERCENT = 20

# Vehicle multipliers as (numerator, denominator)
VEHICLE_MULTIPLIERS = {
    "car": (1, 1),
    "motorbike": (1, 2),
    "van": (3, 2),
}


def parking_fee(
    entry: datetime,
    exit: datetime,
    vehicle: str = "car",
    blue_badge: bool = False,
    validated: bool = False,
    electric: bool = False,
    lost_ticket: bool = False,
) -> int:
    """Return the parking fee in pence."""
    if exit < entry:
        raise ValueError("exit is before entry")

    if lost_ticket:
        return LOST_TICKET_FEE

    if vehicle not in VEHICLE_MULTIPLIERS:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    duration = exit - entry
    if duration <= GRACE_PERIOD:
        return 0

    # weekday(): Monday is 0, Saturday is 5, Sunday is 6
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    # Free hours don't stack and only come off the first block.
    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATION_FREE_HOURS
    else:
        free_hours = 0

    total = 0
    remaining = duration
    while remaining > timedelta(0):
        in_block = min(remaining, BLOCK)
        started_hours = -(-in_block // HOUR)  # ceiling division
        chargeable_hours = max(started_hours - free_hours, 0)
        total += min(chargeable_hours * rate, BLOCK_CAP)
        remaining -= in_block
        free_hours = 0

    numerator, denominator = VEHICLE_MULTIPLIERS[vehicle]
    total = -(-total * numerator // denominator)  # round up

    if electric:
        total -= total * ELECTRIC_DISCOUNT_PERCENT // 100  # discount rounds down

    return total
