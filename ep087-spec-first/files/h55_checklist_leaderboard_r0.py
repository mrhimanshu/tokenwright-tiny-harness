def leaderboard(submissions: list[tuple[str, int, float]], banned=frozenset(), top: int = 10) -> list[dict]:
    banned_keys = {str(name).casefold() for name in banned}

    # per player key: best (points, timestamp), earliest valid submission (timestamp, order, display name), valid count
    best: dict[str, tuple[int, float]] = {}
    first: dict[str, tuple[float, int, str]] = {}
    counts: dict[str, int] = {}

    for order, (name, points, timestamp) in enumerate(submissions):
        if points < 0:
            continue  # cheating submissions are dropped entirely
        key = name.casefold()
        if key in banned_keys:
            continue  # banned players are left out completely

        counts[key] = counts.get(key, 0) + 1

        candidate_first = (timestamp, order, name)
        if key not in first or candidate_first < first[key]:
            first[key] = candidate_first

        current = best.get(key)
        if (current is None
                or points > current[0]
                or (points == current[0] and timestamp < current[1])):
            best[key] = (points, timestamp)

    rows = []
    for key, count in counts.items():
        if count < 3:
            continue  # need at least 3 valid submissions to appear
        points, best_ts = best[key]
        rows.append((-points, best_ts, key, first[key][2]))

    rows.sort()

    if top <= 0:
        return []

    result: list[dict] = []
    rank = 0
    prev_points = None
    for position, (neg_points, _best_ts, _key, display) in enumerate(rows, start=1):
        points = -neg_points
        if points != prev_points:
            rank = position  # competition ranking: ties share rank, next rank skips
            prev_points = points
        result.append({"rank": rank, "player": display, "points": points})
        if len(result) >= top:
            break

    return result
