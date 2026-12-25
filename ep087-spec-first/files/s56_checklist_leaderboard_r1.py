"""Leaderboard built from raw player submissions."""

from dataclasses import dataclass

MIN_VALID_SUBMISSIONS = 3


@dataclass
class _Player:
    name: str
    first_time: float
    best_points: int
    best_time: float
    count: int = 0


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return up to `top` ranked entries as {"rank", "player", "points"} dicts.

    Names are case-insensitive, negative submissions are ignored, and players
    need at least three valid submissions to appear. Equal scores share a rank
    and are ordered by when each player first reached that score.
    """
    if top <= 0:
        return []

    banned_keys = {name.casefold() for name in banned}
    players: dict[str, _Player] = {}

    for name, points, timestamp in submissions:
        key = name.casefold()
        if points < 0 or key in banned_keys:
            continue

        player = players.get(key)
        if player is None:
            player = players[key] = _Player(name, timestamp, points, timestamp)
        else:
            if timestamp < player.first_time:
                player.name = name
                player.first_time = timestamp
            if points > player.best_points or (
                points == player.best_points and timestamp < player.best_time
            ):
                player.best_points = points
                player.best_time = timestamp
        player.count += 1

    eligible = sorted(
        (
            (key, player)
            for key, player in players.items()
            if player.count >= MIN_VALID_SUBMISSIONS
        ),
        key=lambda item: (-item[1].best_points, item[1].best_time, item[0]),
    )

    result: list[dict] = []
    for position, (_, player) in enumerate(eligible[:top], start=1):
        if result and result[-1]["points"] == player.best_points:
            rank = result[-1]["rank"]
        else:
            rank = position
        result.append(
            {"rank": rank, "player": player.name, "points": player.best_points}
        )
    return result
