"""Leaderboard built from raw score submissions."""

from dataclasses import dataclass


@dataclass
class _Player:
    name: str
    first_time: float
    best: int
    best_time: float
    count: int = 1


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return the top players, ranked by their best single submission.

    Names are case-insensitive. Negative submissions are ignored, players
    need at least 3 valid submissions, and banned players are left out.
    Equal scores share a rank and are ordered by who reached the score first.
    """
    banned_keys = {name.casefold() for name in banned}
    players: dict[str, _Player] = {}

    for name, points, timestamp in submissions:
        key = name.casefold()
        if points < 0 or key in banned_keys:
            continue

        player = players.get(key)
        if player is None:
            players[key] = _Player(name, timestamp, points, timestamp)
            continue

        player.count += 1
        if timestamp < player.first_time:
            player.name = name
            player.first_time = timestamp
        if points > player.best or (
            points == player.best and timestamp < player.best_time
        ):
            player.best = points
            player.best_time = timestamp

    eligible = sorted(
        (item for item in players.items() if item[1].count >= 3),
        key=lambda item: (-item[1].best, item[1].best_time, item[0]),
    )

    result: list[dict] = []
    for position, (_, player) in enumerate(eligible[:max(top, 0)], start=1):
        if result and result[-1]["points"] == player.best:
            rank = result[-1]["rank"]
        else:
            rank = position
        result.append({"rank": rank, "player": player.name, "points": player.best})

    return result
