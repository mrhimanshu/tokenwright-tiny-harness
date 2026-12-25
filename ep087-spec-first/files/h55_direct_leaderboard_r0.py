from __future__ import annotations


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """
    Build a ranked leaderboard from (player, points, timestamp) submissions.

    Rules:
    - Player names are case-insensitive; the display name is the spelling
      from the player's earliest valid submission.
    - A player's score is their best single valid submission.
    - Submissions with negative points are dropped.
    - Players need at least 3 valid submissions to appear.
    - Banned names (case-insensitive) are excluded completely.
    - Sort by score descending; ties go to whoever reached the score first
      (earliest timestamp of the best submission).
    - Ranks use competition ranking ("1, 2, 2, 4").
    - Returns at most `top` entries as dicts with rank, player, points.
    """
    banned_keys = {str(name).casefold() for name in banned}

    # Group valid submissions by case-insensitive player key.
    groups: dict[str, list[tuple[float, int, str, int]]] = {}
    for idx, (player, points, ts) in enumerate(submissions):
        if points < 0:
            continue
        key = player.casefold()
        if key in banned_keys:
            continue
        groups.setdefault(key, []).append((ts, idx, player, points))

    rows: list[tuple[int, float, str, str]] = []
    for key, subs in groups.items():
        if len(subs) < 3:
            continue
        # Earliest submission first (ties broken by input order).
        subs.sort(key=lambda s: (s[0], s[1]))
        display_name = subs[0][2]
        best_points = max(s[3] for s in subs)
        best_ts = min(s[0] for s in subs if s[3] == best_points)
        rows.append((best_points, best_ts, key, display_name))

    # Score high to low; ties by earliest best-submission time; then name for determinism.
    rows.sort(key=lambda r: (-r[0], r[1], r[2]))

    result: list[dict] = []
    prev_score = None
    rank = 0
    for position, (score, _ts, _key, display_name) in enumerate(rows, start=1):
        if score != prev_score:
            rank = position
            prev_score = score
        result.append({"rank": rank, "player": display_name, "points": score})

    if top <= 0:
        return []
    return result[:top]
