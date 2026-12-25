"""Leaderboard built from raw player submissions."""


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return up to `top` entries as {"rank", "player", "points"} dicts.

    Names are case-insensitive. Negative-point submissions are discarded
    before anything else. A player needs at least 3 valid submissions, and
    is scored by their best one. Equal scores share a rank (1, 2, 2, 4) and
    are ordered by who reached the score first.
    """
    banned_keys = {name.casefold() for name in banned}
    history: dict[str, list[tuple[str, int, float]]] = {}

    for player, points, timestamp in submissions:
        key = player.casefold()
        if points < 0 or key in banned_keys:
            continue
        history.setdefault(key, []).append((player, points, timestamp))

    standings = []
    for key, entries in history.items():
        if len(entries) < 3:
            continue
        name = min(entries, key=lambda e: e[2])[0]
        _, best, reached = min(entries, key=lambda e: (-e[1], e[2]))
        standings.append((-best, reached, key, name))

    standings.sort()

    result: list[dict] = []
    for position, (negated, _, _, name) in enumerate(standings[:max(top, 0)], 1):
        points = -negated
        if result and result[-1]["points"] == points:
            rank = result[-1]["rank"]
        else:
            rank = position
        result.append({"rank": rank, "player": name, "points": points})

    return result
