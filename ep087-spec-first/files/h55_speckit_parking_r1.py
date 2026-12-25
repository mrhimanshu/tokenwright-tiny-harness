"""Car park fee calculation.

parking_fee() returns the fee in integer pence for a stay. All monetary
arithmetic is integer-only. The function is deterministic and reads no
clock, environment, or configuration.

Rule order:
  1. exit before entry -> ValueError
  2. lost ticket       -> flat fee (vehicle is not checked)
  3. unknown vehicle   -> ValueError (exact, case-sensitive match)
  4. grace (<= 15 min) -> 0
  5. rate from entry weekday (weekend 150p, weekday 250p)
  6. 24-hour blocks counted from entry, started hours per block
  7. free hours (blue badge 3, else validation 1) off the first block only
  8. per-block cap of 1800p, summed
  9. vehicle multiplier, rounded up to the penny
 10. electric discount of 20%, rounded down to the penny
"""

from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Tariff constants (the only place rates, thresholds and caps are defined)
# ---------------------------------------------------------------------------

GRACE = timedelta(minutes=15)
HOUR = timedelta(hours=1)
BLOCK = timedelta(hours=24)

RATE_WEEKDAY = 250          # pence per started hour
RATE_WEEKEND = 150          # pence per started hour, entry on Sat/Sun
WEEKEND_FIRST_WEEKDAY = 5   # datetime.weekday(): Monday=0 ... Saturday=5, Sunday=6
BLOCK_CAP = 1800            # pence per 24-hour block
LOST_TICKET_FEE = 3000      # pence, flat

BLUE_BADGE_FREE_HOURS = 3
VALIDATION_FREE_HOURS = 1
ELECTRIC_PERCENT = 20

# vehicle name -> (numerator, denominator) multiplier, applied with round-up
VEHICLE_TABLE = {
    "car": (1, 1),
    "motorbike": (1, 2),
    "van": (3, 2),
}


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _started_hours(span: timedelta) -> int:
    """Number of started hours in a non-negative span (any part of an hour counts)."""
    hours = span // HOUR
    if span % HOUR:
        hours += 1
    return hours


def _block_count(delta: timedelta) -> int:
    """Number of 24-hour blocks for a positive stay, rounded up.

    An exact multiple of 24 hours produces no extra empty block.
    """
    blocks = delta // BLOCK
    if delta % BLOCK:
        blocks += 1
    return blocks


def _apply_vehicle(total: int, vehicle: str) -> int:
    """Apply the vehicle multiplier, rounding the result up to the penny."""
    numerator, denominator = VEHICLE_TABLE[vehicle]
    return (total * numerator + denominator - 1) // denominator


def _apply_electric_discount(fee: int) -> int:
    """Return the electric discount: 20% of the fee, rounded down to the penny."""
    return fee * ELECTRIC_PERCENT // 100


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parking_fee(
    entry: datetime,
    exit: datetime,
    vehicle: str = 'car',
    blue_badge: bool = False,
    validated: bool = False,
    electric: bool = False,
    lost_ticket: bool = False,
) -> int:
    """Return the car park fee in integer pence.

    Raises ValueError if exit is before entry, or if the vehicle is unknown
    (unless lost_ticket is True, in which case the vehicle is not checked).
    """
    # 1. Time order is checked first, before every other rule.
    delta = exit - entry
    if delta < timedelta(0):
        raise ValueError("exit is before entry")

    # 2. Lost ticket overrides everything else.
    if lost_ticket:
        return LOST_TICKET_FEE

    # 3. Vehicle must be a known type (exact match).
    if vehicle not in VEHICLE_TABLE:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    # 4. Grace period: stays of 15 minutes or less are free.
    if delta <= GRACE:
        return 0

    # 5. Rate is chosen by the entry date only and applies to the whole stay.
    rate = RATE_WEEKEND if entry.weekday() >= WEEKEND_FIRST_WEEKDAY else RATE_WEEKDAY

    # 7. Free hours: blue badge wins over validation; they do not stack.
    if blue_badge:
        free_hours = BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = VALIDATION_FREE_HOURS
    else:
        free_hours = 0

    # 6 and 8. Split into 24-hour blocks from entry, charge each block with
    # started hours, apply free hours to the first block only, and cap each block.
    total = 0
    block_total = _block_count(delta)
    for index in range(block_total):
        block_start = index * BLOCK
        remaining = delta - block_start
        span = BLOCK if remaining > BLOCK else remaining
        hours = _started_hours(span)
        if index == 0:
            hours = max(0, hours - free_hours)
        total += min(hours * rate, BLOCK_CAP)

    # 9. Vehicle multiplier, rounded up to the penny.
    total = _apply_vehicle(total, vehicle)

    # 10. Electric discount, rounded down to the penny.
    if electric:
        total -= _apply_electric_discount(total)

    return total
