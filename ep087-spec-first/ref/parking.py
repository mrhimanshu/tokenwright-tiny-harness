import math
from datetime import datetime
def parking_fee(entry, exit, vehicle="car", blue_badge=False, validated=False, electric=False, lost_ticket=False):
    if exit < entry: raise ValueError
    if lost_ticket: return 3000
    if vehicle not in ("car", "motorbike", "van"): raise ValueError
    secs = (exit - entry).total_seconds()
    if secs <= 15 * 60: return 0
    rate = 150 if entry.weekday() >= 5 else 250
    hours = math.ceil(secs / 3600)
    free = 3 if blue_badge else (1 if validated else 0)
    total = 0; b = 0
    while hours > 0:
        h = min(24, hours); hours -= h
        if b == 0: h = max(0, h - free)
        total += min(1800, h * rate); b += 1
    if vehicle == "motorbike": total = -(-total // 2)
    elif vehicle == "van": total = -(-total * 3 // 2)
    if electric: total -= total * 20 // 100
    return total
