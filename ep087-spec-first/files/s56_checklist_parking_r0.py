"""Car park fee calculation. All money is in integer pence."""

from datetime import datetime, timedelta

GRACE = timedelta(minutes=15)
HOUR = timedelta(hours=1)
BLOCK = timedelta(hours=24)

WEEKDAY_RATE = 250
WEEKEND_RATE = 150
BLOCK_CAP = 1800
LOST_TICKET_FEE = 3000

BLUE_BADGE_FREE_HOURS = 3
VALIDATED_FREE_HOURS = 1

# Vehicle multipliers as (numerator, denominator)
VEHICLE_MULTIPLIERS = {
    "car": (1, 1),
    "motorbike": (1, 2),
    "van": (3, 2),
}

ELECTRIC_DISCOUNT_PERCENT = 20


def _started_hours(duration: timedelta) -> int:
    """Return the number of started hours in a non-negative duration."""
    return -(-duration // HOUR)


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
    unknown (unless the ticket was lost, which overrides the vehicle).
    """
    if exit < entry:
        raise ValueError("exit must not be before entry")

    if lost_ticket:
        return LOST_TICKET_FEE

    if vehicle not in VEHICLE_MULTIPLIERS:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    duration = exit - entry
    if duration <= GRACE:
        return 0

    # The entry day decides the rate for the whole stay (5 = Sat, 6 = Sun).
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATED_FREE_HOURS
    else:
        free_hours = 0

    full_blocks, remainder = divmod(duration, BLOCK)
    block_hours = [24] * full_blocks
    if remainder:
        block_hours.append(_started_hours(remainder))

    total = 0
    for hours in block_hours:
        chargeable = max(hours - free_hours, 0)
        total += min(chargeable * rate, BLOCK_CAP)
        free_hours = 0  # free hours apply to the first block only

    numerator, denominator = VEHICLE_MULTIPLIERS[vehicle]
    total = -(-total * numerator // denominator)  # round up

    if electric:
        total -= total * ELECTRIC_DISCOUNT_PERCENT // 100  # discount rounds down

    return total
