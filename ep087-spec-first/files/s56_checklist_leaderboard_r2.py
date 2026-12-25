"""Leaderboard built from raw score submissions."""

MIN_SUBMISSIONS = 3


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return up to `top` ranked entries as dicts with rank, player and points.

    Names are case-insensitive, negative submissions are ignored, and a player
    needs at least MIN_SUBMISSIONS valid submissions to be listed. Equal scores
    share a rank (1, 2, 2, 4) and are ordered by who reached the score first.
    """
    banned_keys = {name.casefold() for name in banned}
    players: dict[str, dict] = {}

    for name, points, timestamp in submissions:
        key = name.casefold()
        if points < 0 or key in banned_keys:
            continue

        stats = players.get(key)
        if stats is None:
            players[key] = {
                "name": name,
                "first_time": timestamp,
                "best": points,
                "best_time": timestamp,
                "count": 1,
            }
            continue

        stats["count"] += 1
        if timestamp < stats["first_time"]:
            stats["name"] = name
            stats["first_time"] = timestamp
        if points > stats["best"] or (
            points == stats["best"] and timestamp < stats["best_time"]
        ):
            stats["best"] = points
            stats["best_time"] = timestamp

    eligible = sorted(
        (
            (key, stats)
            for key, stats in players.items()
            if stats["count"] >= MIN_SUBMISSIONS
        ),
        key=lambda item: (-item[1]["best"], item[1]["best_time"], item[0]),
    )

    result: list[dict] = []
    for position, (_, stats) in enumerate(eligible[:max(top, 0)], start=1):
        if result and result[-1]["points"] == stats["best"]:
            rank = result[-1]["rank"]
        else:
            rank = position
        result.append(
            {"rank": rank, "player": stats["name"], "points": stats["best"]}
        )

    return result
