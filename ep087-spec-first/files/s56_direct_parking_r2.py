"""Car park fee calculation. All money is in integer pence."""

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

# Vehicle multipliers expressed in halves, to keep the arithmetic in integers.
VEHICLE_HALVES = {"car": 2, "motorbike": 1, "van": 3}

ELECTRIC_DISCOUNT_PERCENT = 20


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
        raise ValueError("exit must not be before entry")
    if lost_ticket:
        return LOST_TICKET_FEE
    if vehicle not in VEHICLE_HALVES:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    stay = exit - entry
    if stay <= GRACE_PERIOD:
        return 0

    # The entry day decides the rate (Monday is 0, so 5 and 6 are the weekend).
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATED_FREE_HOURS
    else:
        free_hours = 0

    # Ceiling division: every started hour counts.
    remaining_hours = -(-stay // ONE_HOUR)

    fee = 0
    while remaining_hours > 0:
        block_hours = min(remaining_hours, HOURS_PER_BLOCK)
        chargeable_hours = max(block_hours - free_hours, 0)
        fee += min(chargeable_hours * rate, BLOCK_CAP)
        remaining_hours -= block_hours
        free_hours = 0  # free hours apply to the first block only

    # Apply the vehicle multiplier, rounding up to the penny.
    fee = (fee * VEHICLE_HALVES[vehicle] + 1) // 2

    if electric:
        # The discount itself is rounded down.
        fee -= fee * ELECTRIC_DISCOUNT_PERCENT // 100

    return fee
