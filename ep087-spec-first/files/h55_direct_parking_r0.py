from datetime import datetime, timedelta

_GRACE = timedelta(minutes=15)
_HOUR_US = 3600 * 10**6
_DAY_US = 24 * _HOUR_US
_ONE_US = timedelta(microseconds=1)

_VEHICLES = {"car", "motorbike", "van"}


def parking_fee(
    entry: datetime,
    exit: datetime,
    vehicle: str = "car",
    blue_badge: bool = False,
    validated: bool = False,
    electric: bool = False,
    lost_ticket: bool = False,
) -> int:
    """Return the car park fee in integer pence."""
    if exit < entry:
        raise ValueError("exit is before entry")

    # Lost ticket overrides everything else (vehicle type is ignored).
    if lost_ticket:
        return 3000

    if vehicle not in _VEHICLES:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    stay = exit - entry
    # Grace: 15:00 exactly is free, anything over is charged.
    if stay <= _GRACE:
        return 0

    # Work in whole microseconds to avoid float issues.
    remaining = stay // _ONE_US

    # Rate is decided by the entry day (Saturday=5, Sunday=6).
    rate = 150 if entry.weekday() >= 5 else 250

    # Blue badge wins over validation; they don't stack.
    if blue_badge:
        free_hours = 3
    elif validated:
        free_hours = 1
    else:
        free_hours = 0

    total = 0
    first_block = True
    while remaining > 0:
        block = min(_DAY_US, remaining)
        # Charge per started hour within this block.
        hours = -(-block // _HOUR_US)
        if first_block:
            hours = max(0, hours - free_hours)
            first_block = False
        total += min(1800, hours * rate)
        remaining -= block

    # Apply vehicle multiplier, rounding up to the penny.
    if vehicle == "motorbike":
        fee = (total + 1) // 2          # ceil(total / 2)
    elif vehicle == "van":
        fee = (3 * total + 1) // 2      # ceil(total * 3 / 2)
    else:
        fee = total

    # Electric: 20% off, discount rounded down to a whole penny.
    if electric:
        fee -= fee // 5

    return fee
