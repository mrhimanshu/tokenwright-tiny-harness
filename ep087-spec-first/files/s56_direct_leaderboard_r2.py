"""Leaderboard built from raw score submissions."""

MIN_SUBMISSIONS = 3


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return up to `top` leaderboard entries.

    Player names are case-insensitive. Each player is scored by their best
    single submission and needs at least MIN_SUBMISSIONS non-negative
    submissions to appear. Ties in score are ordered by who reached it first,
    and share a competition-style rank (1, 2, 2, 4).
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
                "first": timestamp,
                "best": points,
                "best_at": timestamp,
                "count": 1,
            }
            continue

        stats["count"] += 1
        if timestamp < stats["first"]:
            stats["name"], stats["first"] = name, timestamp
        if points > stats["best"] or (
            points == stats["best"] and timestamp < stats["best_at"]
        ):
            stats["best"], stats["best_at"] = points, timestamp

    ordered = sorted(
        (item for item in players.items() if item[1]["count"] >= MIN_SUBMISSIONS),
        key=lambda item: (-item[1]["best"], item[1]["best_at"], item[0]),
    )

    result: list[dict] = []
    for position, (_, stats) in enumerate(ordered[: max(top, 0)], start=1):
        if result and result[-1]["points"] == stats["best"]:
            rank = result[-1]["rank"]
        else:
            rank = position
        result.append({"rank": rank, "player": stats["name"], "points": stats["best"]})

    return result
