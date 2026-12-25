"""Player leaderboard built from a list of score submissions."""

__all__ = ["leaderboard"]

_MIN_SUBMISSIONS = 3


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Rank players by their best single submission.

    Args:
        submissions: (player, points, timestamp) tuples in any order.
        banned: Player names to leave out, matched ignoring case.
        top: Maximum number of entries; zero or less gives an empty list.

    Returns:
        A list of {"rank", "player", "points"} dicts, highest score first.

    Names are matched ignoring case and shown as spelled in the player's
    earliest valid submission. Negative submissions are ignored entirely, and
    players need at least 3 valid submissions to appear. Equal scores share a
    rank (1, 2, 2, 4) and are ordered by when the score was first reached,
    then by case-insensitive name. The arguments are not modified.
    """
    if top <= 0:
        return []

    banned_keys = {name.casefold() for name in banned}
    players = {}

    for name, points, timestamp in submissions:
        if points < 0:
            continue

        key = name.casefold()
        player = players.get(key)
        if player is None:
            players[key] = {
                "name": name,
                "first_at": timestamp,
                "count": 1,
                "best": points,
                "best_at": timestamp,
            }
            continue

        player["count"] += 1

        # Strictly earlier, so equal timestamps keep the first spelling seen.
        if timestamp < player["first_at"]:
            player["name"] = name
            player["first_at"] = timestamp

        if points > player["best"] or (
            points == player["best"] and timestamp < player["best_at"]
        ):
            player["best"] = points
            player["best_at"] = timestamp

    eligible = [
        (key, player)
        for key, player in players.items()
        if player["count"] >= _MIN_SUBMISSIONS and key not in banned_keys
    ]
    eligible.sort(key=lambda item: (-item[1]["best"], item[1]["best_at"], item[0]))

    entries = []
    for position, (_, player) in enumerate(eligible[:top], start=1):
        if entries and entries[-1]["points"] == player["best"]:
            rank = entries[-1]["rank"]
        else:
            rank = position
        entries.append(
            {"rank": rank, "player": player["name"], "points": player["best"]}
        )

    return entries
