from collections import defaultdict


def leaderboard(submissions, banned=frozenset(), top=10):
    """Build a ranked leaderboard from (player, points, timestamp) submissions.

    - Player names are case-insensitive; the display name is the spelling
      from the player's earliest valid submission.
    - Negative-point submissions are discarded.
    - Banned names (case-insensitive) are excluded entirely.
    - A player must have at least 3 valid submissions to appear.
    - Score is the player's best single submission.
    - Sorted by score desc; ties go to whoever reached the score first
      (earliest timestamp of the best submission).
    - Competition ranking: equal scores share a rank, next rank skips.
    - Returns at most `top` dicts with keys: rank, player, points.
    """
    banned_keys = {str(name).casefold() for name in banned}

    # key -> list of (timestamp, input_index, original_name, points)
    valid = defaultdict(list)
    for index, (name, points, timestamp) in enumerate(submissions):
        if points < 0:
            continue
        key = name.casefold()
        if key in banned_keys:
            continue
        valid[key].append((timestamp, index, name, points))

    entries = []
    for key, subs in valid.items():
        if len(subs) < 3:
            continue
        subs.sort(key=lambda s: (s[0], s[1]))
        display_name = subs[0][2]  # spelling from earliest valid submission
        best = min(subs, key=lambda s: (-s[3], s[0], s[1]))
        best_points = best[3]
        best_timestamp = best[0]
        entries.append((-best_points, best_timestamp, key, display_name))

    entries.sort(key=lambda e: (e[0], e[1], e[2]))

    ranked = []
    rank = 0
    previous_points = None
    for position, (neg_points, _timestamp, _key, display_name) in enumerate(entries, start=1):
        points = -neg_points
        if points != previous_points:
            rank = position
            previous_points = points
        ranked.append({"rank": rank, "player": display_name, "points": points})

    return ranked[:max(0, top)]
