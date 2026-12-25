"""Leaderboard computation for (player, points, timestamp) submissions.

Rules implemented:

* Player names are matched case-insensitively with ``str.casefold()``.
  Leading and trailing whitespace is not stripped.
* Submissions with negative points are discarded. Zero points are kept.
* Submissions from banned players (matched case-insensitively) are
  discarded before any other processing.
* A player's score is the maximum points across their valid submissions.
  Scores are never summed.
* A player appears only if they have at least three valid submissions.
* The displayed spelling is taken from the player's earliest valid
  submission (smallest timestamp; ties broken by input position).
* Players are sorted by score descending. Equal scores are ordered by the
  timestamp of the best submission (earliest first), then by the input
  position of that submission.
* Competition ranking: equal scores share a rank, and the next distinct
  score receives its 1-based position (1, 2, 2, 4).
* Ranks are assigned over the full eligible population before truncation.
* At most ``top`` entries are returned (default 10). ``top == 0`` returns
  an empty list. A negative ``top`` raises ``ValueError``.
* The inputs (``submissions`` and ``banned``) are never modified.

Only the standard library is used.
"""

from dataclasses import dataclass


@dataclass(slots=True)
class _PlayerRecord:
    """Running aggregate for one case-folded player identity."""

    display_key: tuple  # (timestamp, index) of the earliest valid submission
    display: str        # spelling from that earliest valid submission
    best_key: tuple     # (-points, timestamp, index) of the best submission
    valid_count: int    # number of valid (non-negative, non-banned) submissions


def _fold(name: str) -> str:
    """Return the caseless comparison form of a player name."""
    return name.casefold()


def _fold_banned(banned) -> frozenset:
    """Return a new frozenset of case-folded banned names."""
    return frozenset(_fold(name) for name in banned)


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Build a ranked leaderboard of player best scores.

    Args:
        submissions: Iterable of ``(player, points, timestamp)`` tuples.
            ``points`` is an int and ``timestamp`` is a number where a
            smaller value means an earlier submission.
        banned: Names to exclude entirely. Matching is case-insensitive.
        top: Maximum number of entries to return. Must be non-negative.

    Returns:
        A list of dicts with exactly the keys ``rank`` (int), ``player``
        (str, the displayed spelling), and ``points`` (int, the best
        score), ordered by rank and truncated to ``top`` entries.

    Raises:
        ValueError: If ``top`` is negative.
    """
    if top < 0:
        raise ValueError("top must be non-negative")

    banned_folded = _fold_banned(banned)
    records: dict[str, _PlayerRecord] = {}

    # Single pass: each submission is filtered, then folded into its
    # player's running aggregate.
    for index, (name, points, timestamp) in enumerate(submissions):
        if points < 0:
            continue
        folded = _fold(name)
        if folded in banned_folded:
            continue

        first_key = (timestamp, index)
        best_key = (-points, timestamp, index)

        rec = records.get(folded)
        if rec is None:
            rec = _PlayerRecord(first_key, name, best_key, 0)
            records[folded] = rec
        elif first_key < rec.display_key:
            rec.display_key = first_key
            rec.display = name
        if best_key < rec.best_key:
            rec.best_key = best_key
        rec.valid_count += 1

    # Minimum-submission rule, applied after counting valid entries.
    eligible = [rec for rec in records.values() if rec.valid_count >= 3]

    # Sort by (-points, best timestamp, best input index): points
    # descending, then earliest best submission first.
    eligible.sort(key=lambda rec: rec.best_key)

    # Competition ranks over the full ordering, before truncation.
    ranked: list[dict] = []
    previous_score = None
    current_rank = 0
    for position, rec in enumerate(eligible, start=1):
        score = -rec.best_key[0]
        if score != previous_score:
            current_rank = position
            previous_score = score
        ranked.append(
            {"rank": current_rank, "player": rec.display, "points": score}
        )

    return ranked[:top]
