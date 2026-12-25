"""Player leaderboard built from score submissions (Python 3.11, stdlib only)."""


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Rank players by their best single submission.

    Args:
        submissions: (player, points, timestamp) tuples, in any order.
        banned: player names to leave out, matched case-insensitively.
        top: maximum number of entries; 0 or less gives an empty list.

    Rules:
        * Submissions with negative points are ignored entirely.
        * Names are case-insensitive. The spelling shown is from the player's
          earliest valid submission (first in input order if timestamps tie).
        * A player needs at least 3 valid submissions to appear.
        * Order is by best score (high to low), then by when that score was
          first reached, then by name ignoring case.
        * Ranks are competition style (1, 2, 2, 4).

    Returns:
        A list of {"rank": int, "player": str, "points": int} dicts.
    """
    banned_keys = {name.casefold() for name in banned}
    players: dict[str, dict] = {}

    for name, points, timestamp in submissions:
        if points < 0:
            continue

        key = name.casefold()
        if key in banned_keys:
            continue

        record = players.get(key)
        if record is None:
            players[key] = {
                "name": name,
                "first_time": timestamp,
                "count": 1,
                "points": points,
                "best_time": timestamp,
            }
            continue

        record["count"] += 1

        if timestamp < record["first_time"]:
            record["name"] = name
            record["first_time"] = timestamp

        if points > record["points"]:
            record["points"] = points
            record["best_time"] = timestamp
        elif points == record["points"] and timestamp < record["best_time"]:
            record["best_time"] = timestamp

    eligible = sorted(
        (item for item in players.items() if item[1]["count"] >= 3),
        key=lambda item: (-item[1]["points"], item[1]["best_time"], item[0]),
    )

    result: list[dict] = []
    for position, (_, record) in enumerate(eligible, start=1):
        if result and result[-1]["points"] == record["points"]:
            rank = result[-1]["rank"]
        else:
            rank = position
        result.append(
            {"rank": rank, "player": record["name"], "points": record["points"]}
        )

    return result[:max(top, 0)]
