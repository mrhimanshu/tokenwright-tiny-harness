from typing import Iterable


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned: Iterable[str] = frozenset(),
    top: int = 10,
) -> list[dict]:
    """Build a ranked leaderboard from (player, points, timestamp) submissions.

    Rules:
      * Player names are case-insensitive. The displayed spelling is taken
        from the player's earliest valid submission.
      * Negative-point submissions are cheating and are discarded entirely.
      * Banned names (case-insensitive) are excluded completely.
      * A player appears only with at least 3 valid submissions.
      * A player's score is their best single submission.
      * Sorted by score descending; ties go to whoever reached that score
        first (earliest timestamp of the best submission).
      * Ranks use competition ranking ("1, 2, 2, 4"): equal scores share a
        rank and the next rank is skipped.
      * At most `top` entries are returned.
    """
    banned_keys = {str(name).casefold() for name in banned}

    # key -> list of (timestamp, points, original spelling)
    groups: dict[str, list[tuple[float, int, str]]] = {}
    for player, points, timestamp in submissions:
        if points < 0:
            continue  # cheating: drop entirely
        key = player.casefold()
        if key in banned_keys:
            continue
        groups.setdefault(key, []).append((timestamp, points, player))

    rows = []  # (key, display_name, best_points, best_timestamp)
    for key, subs in groups.items():
        if len(subs) < 3:
            continue
        # Display spelling from the earliest valid submission.
        display = min(subs, key=lambda s: s[0])[2]
        best_points = max(points for _, points, _ in subs)
        # Earliest timestamp among submissions achieving the best score.
        best_ts = min(ts for ts, points, _ in subs if points == best_points)
        rows.append((key, display, best_points, best_ts))

    rows.sort(key=lambda r: (-r[2], r[3], r[0]))

    if top <= 0:
        return []

    result: list[dict] = []
    prev_points = None
    rank = 0
    for position, (_, name, points, _) in enumerate(rows, start=1):
        if points != prev_points:
            rank = position
            prev_points = points
        result.append({"rank": rank, "player": name, "points": points})
        if len(result) >= top:
            break
    return result
