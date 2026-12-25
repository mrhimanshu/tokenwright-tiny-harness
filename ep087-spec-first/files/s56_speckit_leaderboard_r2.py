"""Leaderboard built from a list of (player, points, timestamp) submissions."""

_MIN_SUBMISSIONS = 3


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return the ranked leaderboard as dicts of rank, player and points.

    Submissions with negative points are ignored. Player names and banned
    names are matched without regard to case, and each player is shown as
    spelled in their earliest valid submission. A player needs at least 3
    valid submissions, and their score is the best single one.

    Entries are ordered by score (high to low), then by when that score was
    first reached, then by name. Equal scores share a rank (1, 2, 2, 4).
    At most `top` entries are returned; a `top` of 0 or less returns none.
    The inputs are not modified.
    """
    banned_keys = {name.casefold() for name in banned}
    valid = [entry for entry in submissions if entry[1] >= 0]

    players = {}
    # The sort is stable, so equal timestamps keep their input order.
    for name, points, timestamp in sorted(valid, key=lambda entry: entry[2]):
        key = name.casefold()
        record = players.get(key)
        if record is None:
            players[key] = {
                "name": name,
                "count": 1,
                "best": points,
                "best_time": timestamp,
            }
            continue

        record["count"] += 1
        # Strictly greater keeps the time the best was first reached.
        if points > record["best"]:
            record["best"] = points
            record["best_time"] = timestamp

    eligible = [
        (key, record)
        for key, record in players.items()
        if record["count"] >= _MIN_SUBMISSIONS and key not in banned_keys
    ]
    eligible.sort(
        key=lambda item: (-item[1]["best"], item[1]["best_time"], item[0])
    )

    results = []
    for position, (_, record) in enumerate(eligible, start=1):
        if results and results[-1]["points"] == record["best"]:
            rank = results[-1]["rank"]
        else:
            rank = position
        results.append(
            {"rank": rank, "player": record["name"], "points": record["best"]}
        )

    return results[:max(top, 0)]
