"""Car park parking fee calculation. All money is in integer pence."""

from datetime import datetime, timedelta

GRACE_PERIOD = timedelta(minutes=15)
BLOCK_LENGTH = timedelta(days=1)
HOUR = timedelta(hours=1)

WEEKDAY_RATE = 250
WEEKEND_RATE = 150
BLOCK_CAP = 1800
LOST_TICKET_FEE = 3000

BLUE_BADGE_FREE_HOURS = 3
VALIDATION_FREE_HOURS = 1
ELECTRIC_DISCOUNT_PERCENT = 20

# Vehicle multipliers expressed in halves, to avoid floating point.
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
    unsupported and the ticket is not lost.
    """
    if exit < entry:
        raise ValueError("exit must not be before entry")

    if lost_ticket:
        return LOST_TICKET_FEE

    if vehicle not in VEHICLE_HALVES:
        raise ValueError(f"unsupported vehicle type: {vehicle!r}")

    duration = exit - entry
    if duration <= GRACE_PERIOD:
        return 0

    # Split into 24-hour blocks from entry, each measured in started hours.
    full_blocks, remainder = divmod(duration, BLOCK_LENGTH)
    block_hours = [24] * full_blocks
    if remainder:
        block_hours.append(-(-remainder // HOUR))

    # Free hours apply to the first block only; blue badge takes precedence.
    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATION_FREE_HOURS
    else:
        free_hours = 0
    block_hours[0] = max(block_hours[0] - free_hours, 0)

    # The entry day decides the rate for the whole stay (5, 6 = Sat, Sun).
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE
    total = sum(min(hours * rate, BLOCK_CAP) for hours in block_hours)

    # Vehicle adjustment, rounded up to the penny.
    total = -(-total * VEHICLE_HALVES[vehicle] // 2)

    # Electric discount, with the discount itself rounded down.
    if electric:
        total -= total * ELECTRIC_DISCOUNT_PERCENT // 100

    return total
