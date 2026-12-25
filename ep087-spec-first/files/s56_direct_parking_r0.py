"""Car park pricing. All money is in integer pence."""

from datetime import datetime, timedelta

GRACE_PERIOD = timedelta(minutes=15)
HOUR = timedelta(hours=1)
BLOCK = timedelta(hours=24)

WEEKDAY_RATE = 250
WEEKEND_RATE = 150  # decided by the entry day, applies to the whole stay
BLOCK_CAP = 1800
LOST_TICKET_FEE = 3000

BLUE_BADGE_FREE_HOURS = 3
VALIDATED_FREE_HOURS = 1

# Vehicle multipliers as (numerator, denominator).
VEHICLE_MULTIPLIERS = {
    "car": (1, 1),
    "motorbike": (1, 2),
    "van": (3, 2),
}

ELECTRIC_DISCOUNT_PERCENT = 20


def _started_hours(duration: timedelta) -> int:
    """Number of hours begun in the duration (rounds up)."""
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
    unknown (unless the ticket is lost, in which case vehicle is ignored).
    """
    if exit < entry:
        raise ValueError("exit is before entry")

    if lost_ticket:
        return LOST_TICKET_FEE

    if vehicle not in VEHICLE_MULTIPLIERS:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    stay = exit - entry
    if stay <= GRACE_PERIOD:
        return 0

    # weekday(): Monday is 0, Saturday is 5, Sunday is 6.
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    if blue_badge:  # takes priority over validation; they don't stack
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATED_FREE_HOURS
    else:
        free_hours = 0

    full_blocks, remainder = divmod(stay, BLOCK)
    block_hours = [24] * full_blocks
    if remainder:
        block_hours.append(_started_hours(remainder))

    # Free hours only ever come off the first block, before rate and cap.
    block_hours[0] = max(block_hours[0] - free_hours, 0)

    total = sum(min(hours * rate, BLOCK_CAP) for hours in block_hours)

    numerator, denominator = VEHICLE_MULTIPLIERS[vehicle]
    total = -(-total * numerator // denominator)  # round up to the penny

    if electric:
        total -= total * ELECTRIC_DISCOUNT_PERCENT // 100  # discount rounds down

    return total
