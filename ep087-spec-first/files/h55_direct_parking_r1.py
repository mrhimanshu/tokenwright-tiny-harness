from datetime import datetime, timedelta

_MICROS_PER_HOUR = 3600 * 10**6
_GRACE_MICROS = 15 * 60 * 10**6
_BLOCK_CAP_PENCE = 1800
_LOST_TICKET_PENCE = 3000
_VEHICLE_TYPES = ("car", "motorbike", "van")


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

    if lost_ticket:
        return _LOST_TICKET_PENCE

    if vehicle not in _VEHICLE_TYPES:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    # Exact duration in microseconds (avoids float rounding issues).
    stay_us = (exit - entry) // timedelta(microseconds=1)

    # Grace period: 15:00 is free, 15:00.000001 is not.
    if stay_us <= _GRACE_MICROS:
        return 0

    # Charged per started hour, whole stay including grace.
    total_hours = -(-stay_us // _MICROS_PER_HOUR)  # ceiling division

    # Weekend rate decided by the entry day (Saturday=5, Sunday=6).
    rate = 150 if entry.weekday() >= 5 else 250

    # Free hours: blue badge wins over validation; they don't stack.
    if blue_badge:
        free_hours = 3
    elif validated:
        free_hours = 1
    else:
        free_hours = 0

    # Split into 24-hour blocks counted from entry; last block may be partial.
    num_blocks = -(-total_hours // 24)
    remaining = total_hours
    subtotal = 0
    for i in range(num_blocks):
        block_hours = min(24, remaining)
        remaining -= block_hours
        if i == 0:
            # Free hours only ever come off the first block.
            block_hours = max(0, block_hours - free_hours)
        subtotal += min(block_hours * rate, _BLOCK_CAP_PENCE)

    # Apply vehicle multiplier, rounding UP to the penny.
    if vehicle == "car":
        fee = subtotal
    elif vehicle == "motorbike":
        fee = (subtotal + 1) // 2          # ceil(subtotal / 2)
    else:  # van
        fee = (3 * subtotal + 1) // 2      # ceil(subtotal * 1.5)

    # Electric: 20% off, discount rounded DOWN to a whole penny.
    if electric:
        fee -= fee // 5                    # floor(fee * 0.2)

    return fee
