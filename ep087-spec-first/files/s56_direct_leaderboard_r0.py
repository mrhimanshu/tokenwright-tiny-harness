"""Leaderboard built from raw score submissions."""


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return the top players ranked by their best single submission.

    Each entry is a dict with the keys "rank", "player" and "points".
    Negative submissions are discarded before anything else is considered.
    Players need at least 3 valid submissions to appear.
    Equal scores share a rank (1, 2, 2, 4) and are ordered by who got there first.
    """
    banned_keys = {name.casefold() for name in banned}
    history: dict[str, list[tuple[float, int, str]]] = {}

    for player, points, timestamp in submissions:
        key = player.casefold()
        if points < 0 or key in banned_keys:
            continue
        history.setdefault(key, []).append((timestamp, points, player))

    standings = []
    for key, entries in history.items():
        if len(entries) < 3:
            continue
        display_name = min(entries, key=lambda e: e[0])[2]
        reached_at, best, _ = min(entries, key=lambda e: (-e[1], e[0]))
        standings.append((-best, reached_at, key, display_name))

    standings.sort()

    result: list[dict] = []
    rank = 0
    previous_points = None
    for position, (negated, _, _, name) in enumerate(standings[:max(top, 0)], start=1):
        points = -negated
        if points != previous_points:
            rank = position
            previous_points = points
        result.append({"rank": rank, "player": name, "points": points})

    return result
