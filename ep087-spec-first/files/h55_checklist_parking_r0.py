from datetime import datetime, timedelta

_US_PER_SECOND = 1_000_000
_HOUR_US = 3600 * _US_PER_SECOND
_GRACE_US = 15 * 60 * _US_PER_SECOND
_BLOCK_US = 24 * _HOUR_US

_RATE_WEEKDAY = 250   # pence per hour, entry Mon-Fri
_RATE_WEEKEND = 150   # pence per hour, entry Sat/Sun
_BLOCK_CAP = 1800     # pence per 24-hour block
_LOST_TICKET_FEE = 3000

_BLUE_BADGE_FREE_HOURS = 3
_VALIDATED_FREE_HOURS = 1

# vehicle -> (numerator, denominator) applied to the summed blocks
_VEHICLE_MULTIPLIERS = {
    "car": (1, 1),
    "motorbike": (1, 2),
    "van": (3, 2),
}


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def parking_fee(
    entry: datetime,
    exit: datetime,
    vehicle: str = 'car',
    blue_badge: bool = False,
    validated: bool = False,
    electric: bool = False,
    lost_ticket: bool = False,
) -> int:
    if exit < entry:
        raise ValueError("exit is before entry")

    if lost_ticket:
        return _LOST_TICKET_FEE

    if vehicle not in _VEHICLE_MULTIPLIERS:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    # Exact duration in integer microseconds.
    total_us = (exit - entry) // timedelta(microseconds=1)

    if total_us <= _GRACE_US:
        return 0

    rate = _RATE_WEEKEND if entry.weekday() >= 5 else _RATE_WEEKDAY

    if blue_badge:
        free_hours = _BLUE_BADGE_FREE_HOURS
    elif validated:
        free_hours = _VALIDATED_FREE_HOURS
    else:
        free_hours = 0

    block_count = _ceil_div(total_us, _BLOCK_US)
    subtotal = 0
    for i in range(block_count):
        block_us = min(_BLOCK_US, total_us - i * _BLOCK_US)
        hours = _ceil_div(block_us, _HOUR_US)
        if i == 0:
            hours = max(0, hours - free_hours)
        subtotal += min(hours * rate, _BLOCK_CAP)

    num, den = _VEHICLE_MULTIPLIERS[vehicle]
    fee = _ceil_div(subtotal * num, den)

    if electric:
        fee -= fee // 5  # discount is floor(20%), so the fee keeps the remainder

    return fee
