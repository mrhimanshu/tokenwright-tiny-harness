"""Car park pricing. All money values are integer pence."""

from datetime import datetime, timedelta

GRACE = timedelta(minutes=15)
HOUR = timedelta(hours=1)
HOURS_PER_BLOCK = 24

WEEKDAY_RATE = 250
WEEKEND_RATE = 150
BLOCK_CAP = 1800
LOST_TICKET_FEE = 3000

BLUE_BADGE_FREE_HOURS = 3
VALIDATED_FREE_HOURS = 1
ELECTRIC_DISCOUNT_PERCENT = 20

# Vehicle multipliers as (numerator, denominator).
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
    """Return the parking fee in pence.

    Raises ValueError if exit is before entry, or if the vehicle type is
    unknown (unless the ticket is lost, which overrides the vehicle).
    """
    if exit < entry:
        raise ValueError("exit is before entry")
    if lost_ticket:
        return LOST_TICKET_FEE
    if vehicle not in VEHICLE_MULTIPLIERS:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    duration = exit - entry
    if duration <= GRACE:
        return 0

    # The entry day decides the rate for the whole stay (5, 6 = Sat, Sun).
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATED_FREE_HOURS
    else:
        free_hours = 0

    remaining_hours = -(-duration // HOUR)  # started hours
    total = 0
    while remaining_hours > 0:
        block_hours = min(remaining_hours, HOURS_PER_BLOCK)
        chargeable_hours = max(block_hours - free_hours, 0)
        total += min(chargeable_hours * rate, BLOCK_CAP)
        remaining_hours -= block_hours
        free_hours = 0  # free hours apply to the first block only

    numerator, denominator = VEHICLE_MULTIPLIERS[vehicle]
    total = -(-total * numerator // denominator)  # round up

    if electric:
        total -= total * ELECTRIC_DISCOUNT_PERCENT // 100

    return total
