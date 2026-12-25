from typing import Iterable


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Build a ranked leaderboard from (player, points, timestamp) submissions.

    Rules:
    - Player names are case-insensitive. The display spelling is taken from the
      player's earliest valid submission.
    - Negative-point submissions are dropped entirely.
    - Banned names (case-insensitive) are excluded completely.
    - A player appears only with at least 3 valid submissions.
    - A player's score is their best single valid submission.
    - Sorted by score descending; ties go to whoever reached the score first
      (earliest timestamp of the best submission).
    - Ranks use competition ranking ("1, 2, 2, 4"): equal scores share a rank.
    - Returns at most `top` entries as dicts with keys rank, player, points.
    """
    banned_keys = {str(name).casefold() for name in banned}

    # key -> accumulated stats for that player
    stats: dict[str, dict] = {}

    for player, points, ts in submissions:
        if points < 0:
            continue  # cheating submissions are dropped
        key = player.casefold()
        if key in banned_keys:
            continue

        st = stats.get(key)
        if st is None:
            st = {
                "count": 0,
                "name": player,
                "first_ts": ts,
                "best_points": points,
                "best_ts": ts,
            }
            stats[key] = st

        st["count"] += 1

        # Display name comes from the earliest valid submission.
        if ts < st["first_ts"]:
            st["first_ts"] = ts
            st["name"] = player

        # Best submission: highest points; among equal points, earliest timestamp.
        if points > st["best_points"] or (
            points == st["best_points"] and ts < st["best_ts"]
        ):
            st["best_points"] = points
            st["best_ts"] = ts

    eligible = [
        (key, st) for key, st in stats.items() if st["count"] >= 3
    ]

    eligible.sort(key=lambda item: (-item[1]["best_points"], item[1]["best_ts"], item[0]))

    result: list[dict] = []
    prev_points = None
    current_rank = 0
    for position, (_, st) in enumerate(eligible, start=1):
        if st["best_points"] != prev_points:
            current_rank = position
            prev_points = st["best_points"]
        result.append(
            {
                "rank": current_rank,
                "player": st["name"],
                "points": st["best_points"],
            }
        )

    limit = max(0, int(top))
    return result[:limit]
