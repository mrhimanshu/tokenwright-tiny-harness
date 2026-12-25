from datetime import datetime, timedelta

_GRACE_US = 15 * 60 * 10**6          # 15 minutes in microseconds
_HOUR_US = 3600 * 10**6
_BLOCK_US = 24 * _HOUR_US            # 24-hour charging blocks
_BLOCK_CAP = 1800                    # pence per block
_LOST_TICKET_FEE = 3000              # pence
_VEHICLES = ("car", "motorbike", "van")


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def parking_fee(entry: datetime, exit: datetime, vehicle: str = 'car',
                blue_badge: bool = False, validated: bool = False,
                electric: bool = False, lost_ticket: bool = False) -> int:
    """Return the car park fee in integer pence."""
    if exit < entry:
        raise ValueError("exit is before entry")

    # Lost ticket overrides everything except the time-order check.
    if lost_ticket:
        return _LOST_TICKET_FEE

    if not isinstance(vehicle, str) or vehicle not in _VEHICLES:
        raise ValueError(f"unknown vehicle type: {vehicle!r}")

    # Exact integer duration in microseconds.
    total_us = (exit - entry) // timedelta(microseconds=1)

    # Grace period: at or under 15 minutes is free; past it, the whole stay is charged.
    if total_us <= _GRACE_US:
        return 0

    # Rate is decided by the entry day (Saturday=5, Sunday=6).
    rate = 150 if entry.weekday() >= 5 else 250

    # Blue badge wins over validation; they do not stack.
    if blue_badge:
        free_hours = 3
    elif validated:
        free_hours = 1
    else:
        free_hours = 0

    # Sum 24-hour blocks counted from entry; each is capped.
    fee = 0
    n_blocks = _ceil_div(total_us, _BLOCK_US)
    for i in range(n_blocks):
        block_start = i * _BLOCK_US
        block_len = min(_BLOCK_US, total_us - block_start)
        hours = _ceil_div(block_len, _HOUR_US)  # started hours
        if i == 0:
            hours = max(0, hours - free_hours)  # free hours only in first block
        fee += min(hours * rate, _BLOCK_CAP)

    # Vehicle multiplier, rounded up to the penny (integer arithmetic).
    if vehicle == "motorbike":
        fee = _ceil_div(fee, 2)
    elif vehicle == "van":
        fee = _ceil_div(3 * fee, 2)

    # Electric: 20% off, discount rounded down to a whole penny.
    if electric:
        discount = fee * 20 // 100
        fee -= discount

    return fee
