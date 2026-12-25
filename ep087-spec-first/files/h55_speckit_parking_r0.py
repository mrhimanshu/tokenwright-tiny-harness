"""Car park fee calculation.

parking_fee() returns the fee in integer pence for a stay between two naive
datetimes. Rules (see specs/001-car-park-fee/spec.md):

1. exit before entry raises ValueError (checked first, always).
2. lost_ticket=True returns a flat 3000 pence, regardless of other inputs.
3. vehicle must be "car", "motorbike" or "van" (case-sensitive), else ValueError.
4. A stay of 15 minutes or less (900 s exactly is free) costs 0.
5. Otherwise the whole stay is charged, per started hour, at 250 pence/hour,
   or 150 pence/hour if the entry date is a Saturday or Sunday.
6. The stay is split into consecutive 24-hour blocks counted from entry. Each
   block is charged started_hours * rate, capped at 1800 pence. The final
   block may be partial.
7. Free hours (blue badge 3, validation 1; blue badge wins) reduce the chargeable
   hours of the first block only, before rate and cap, never below zero.
8. The block total is multiplied by the vehicle factor (car 1, motorbike 1/2,
   van 3/2), rounded up to the penny.
9. electric=True takes 20% off, with the discount rounded down to the penny.

All time arithmetic uses integer microseconds and all money uses integer pence,
so results are exact and deterministic.
"""

from datetime import datetime, timedelta
from types import MappingProxyType

HOUR_US = 3_600_000_000             # microseconds per hour
DAY_US = 24 * HOUR_US               # length of one charging block
GRACE_US = 15 * 60_000_000          # 15 minutes, inclusive free threshold
WEEKDAY_RATE = 250                  # pence per started hour
WEEKEND_RATE = 150                  # pence per started hour (entry on Sat/Sun)
BLOCK_CAP = 1800                    # pence per 24-hour block
LOST_TICKET_FEE = 3000              # pence, flat
BLUE_BADGE_FREE_HOURS = 3
VALIDATION_FREE_HOURS = 1
ELECTRIC_DISCOUNT_PERCENT = 20

# vehicle -> (numerator, denominator) of the exact multiplier
VEHICLE_MULT = MappingProxyType({
    "car": (1, 1),
    "motorbike": (1, 2),
    "van": (3, 2),
})


def ceil_div(a: int, b: int) -> int:
    """Exact integer ceiling of a / b for b > 0."""
    return -(-a // b)


def stay_microseconds(entry: datetime, exit: datetime) -> int:
    """Exact elapsed time from entry to exit in whole microseconds.

    Negative if exit is before entry.
    """
    return (exit - entry) // timedelta(microseconds=1)


def parking_fee(entry: datetime, exit: datetime, vehicle: str = 'car',
                blue_badge: bool = False, validated: bool = False,
                electric: bool = False, lost_ticket: bool = False) -> int:
    """Return the car park fee in integer pence.

    Raises ValueError if exit is before entry, or if vehicle is not one of
    "car", "motorbike", "van" (unless lost_ticket=True, see module docs).
    """
    total_us = stay_microseconds(entry, exit)

    # 1. Exit before entry always raises, even for a lost ticket.
    if total_us < 0:
        raise ValueError("exit is before entry")

    # 2. Lost ticket overrides the whole calculation.
    if lost_ticket:
        return LOST_TICKET_FEE

    # 3. Vehicle validation (case-sensitive, no trimming).
    if vehicle not in VEHICLE_MULT:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    # 4. Grace period: 15 minutes or less is free.
    if total_us <= GRACE_US:
        return 0

    # 5. Entry-day tariff. weekday(): Monday=0 ... Saturday=5, Sunday=6.
    rate = WEEKEND_RATE if entry.weekday() >= 5 else WEEKDAY_RATE

    # 7. Free-hour allowance. Blue badge wins; allowances never add.
    if blue_badge:
        free = BLUE_BADGE_FREE_HOURS
    elif validated:
        free = VALIDATION_FREE_HOURS
    else:
        free = 0

    # 6. Charge 24-hour blocks counted from entry; the last may be partial.
    subtotal = 0
    remaining = total_us
    first_block = True
    while remaining > 0:
        length = min(DAY_US, remaining)
        hours = ceil_div(length, HOUR_US)
        if first_block:
            hours = max(0, hours - free)
            first_block = False
        subtotal += min(hours * rate, BLOCK_CAP)
        remaining -= length

    # 8. Vehicle multiplier, rounded up to the penny.
    num, den = VEHICLE_MULT[vehicle]
    fee = ceil_div(subtotal * num, den)

    # 9. Electric discount: 20%, with the discount rounded down to the penny.
    if electric:
        discount = fee * ELECTRIC_DISCOUNT_PERCENT // 100
        fee -= discount

    return int(fee)
