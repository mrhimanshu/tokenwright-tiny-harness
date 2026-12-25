from datetime import datetime, timedelta

_MICRO = timedelta(microseconds=1)
_HOUR_US = 3600 * 10**6
_DAY_US = 24 * _HOUR_US
_GRACE_US = 15 * 60 * 10**6
_BLOCK_CAP = 1800
_VEHICLES = ("car", "motorbike", "van")


def parking_fee(
    entry: datetime,
    exit: datetime,
    vehicle: str = "car",
    blue_badge: bool = False,
    validated: bool = False,
    electric: bool = False,
    lost_ticket: bool = False,
) -> int:
    # Exit before entry is always an error, even for a lost ticket.
    if exit < entry:
        raise ValueError("exit is before entry")

    # Lost ticket overrides everything else.
    if lost_ticket:
        return 3000

    if vehicle not in _VEHICLES:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    # Exact duration in microseconds (integer arithmetic avoids float error).
    duration_us = (exit - entry) // _MICRO

    # Grace period: stays of 15 minutes or less are free.
    if duration_us <= _GRACE_US:
        return 0

    # Rate is decided by the entry day.
    rate = 150 if entry.weekday() >= 5 else 250

    # Free hours: blue badge wins over validation; they don't stack.
    if blue_badge:
        free_hours = 3
    elif validated:
        free_hours = 1
    else:
        free_hours = 0

    # Split the stay into 24-hour blocks counted from entry.
    num_blocks = -(-duration_us // _DAY_US)  # ceiling division

    total = 0
    for k in range(num_blocks):
        remaining_us = duration_us - k * _DAY_US
        block_us = min(remaining_us, _DAY_US)
        hours = -(-block_us // _HOUR_US)  # started hours in this block

        if k == 0:
            hours = max(0, hours - free_hours)

        total += min(hours * rate, _BLOCK_CAP)

    # Vehicle adjustment, rounding up to the penny.
    if vehicle == "motorbike":
        total = -(-total // 2)              # ceil(total / 2)
    elif vehicle == "van":
        total = -(-(3 * total) // 2)        # ceil(total * 1.5)
    # "car" pays as is.

    # Electric: 20% off, discount rounded down to a whole penny.
    if electric:
        discount = total // 5               # floor(total * 0.2)
        total -= discount

    return int(total)
