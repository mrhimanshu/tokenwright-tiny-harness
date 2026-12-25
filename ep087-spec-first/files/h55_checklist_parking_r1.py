from datetime import datetime, timedelta

_MINUTE_US = 60 * 10**6
_HOUR_US = 60 * _MINUTE_US
_DAY_US = 24 * _HOUR_US
_GRACE_US = 15 * _MINUTE_US

_WEEKDAY_RATE = 250
_WEEKEND_RATE = 150
_BLOCK_CAP = 1800
_LOST_TICKET_FEE = 3000

_BADGE_FREE_HOURS = 3
_VALIDATION_FREE_HOURS = 1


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

    if vehicle not in ('car', 'motorbike', 'van'):
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    duration_us = (exit - entry) // timedelta(microseconds=1)

    if duration_us <= _GRACE_US:
        return 0

    rate = _WEEKEND_RATE if entry.weekday() >= 5 else _WEEKDAY_RATE

    if blue_badge:
        free_hours = _BADGE_FREE_HOURS
    elif validated:
        free_hours = _VALIDATION_FREE_HOURS
    else:
        free_hours = 0

    total = 0
    remaining = duration_us
    first_block = True
    while remaining > 0:
        block_us = min(_DAY_US, remaining)
        hours = _ceil_div(block_us, _HOUR_US)
        if first_block:
            hours = max(0, hours - free_hours)
            first_block = False
        total += min(hours * rate, _BLOCK_CAP)
        remaining -= block_us

    if vehicle == 'motorbike':
        fee = _ceil_div(total, 2)
    elif vehicle == 'van':
        fee = _ceil_div(total * 3, 2)
    else:
        fee = total

    if electric:
        fee -= fee // 5

    return fee
