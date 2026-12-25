"""Car park fee calculation. All amounts are integer pence."""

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
ELECTRIC_DISCOUNT_PERCENT = 20

VEHICLES = ("car", "motorbike", "van")


def parking_fee(
    entry: datetime,
    exit: datetime,
    vehicle: str = "car",
    blue_badge: bool = False,
    validated: bool = False,
    electric: bool = False,
    lost_ticket: bool = False,
) -> int:
    """Return the parking fee in pence for a stay between two naive datetimes.

    Raises ValueError if exit is before entry, or if the vehicle type is
    unknown and the ticket has not been lost.
    """
    if exit < entry:
        raise ValueError("exit must not be before entry")
    if lost_ticket:
        return LOST_TICKET_FEE
    if vehicle not in VEHICLES:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    remaining = exit - entry
    if remaining <= GRACE:
        return 0

    # The entry day sets the rate for the whole stay (5 = Sat, 6 = Sun).
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATED_FREE_HOURS
    else:
        free_hours = 0

    total = 0
    while remaining > timedelta(0):
        block = min(remaining, BLOCK)
        started_hours = -(-block // HOUR)
        chargeable_hours = max(started_hours - free_hours, 0)
        total += min(chargeable_hours * rate, BLOCK_CAP)
        free_hours = 0  # Free hours apply to the first block only.
        remaining -= block

    if vehicle == "motorbike":
        fee = (total + 1) // 2  # Half, rounded up.
    elif vehicle == "van":
        fee = (total * 3 + 1) // 2  # One and a half times, rounded up.
    else:
        fee = total

    if electric:
        fee -= fee * ELECTRIC_DISCOUNT_PERCENT // 100  # Discount rounded down.

    return fee
