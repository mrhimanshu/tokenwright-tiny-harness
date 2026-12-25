"""Player leaderboard ranking.

Public API:
    leaderboard(submissions, banned=frozenset(), top=10) -> list[dict]

Rules:
    * Submissions with negative points are discarded before anything else.
    * Player names are compared case-insensitively using str.casefold().
      The display spelling comes from the player's earliest valid
      submission (smallest timestamp, then first in input order).
    * Banned names (also case-insensitive) are removed completely, so their
      submissions do not count toward eligibility or spelling.
    * A player's score is their best (maximum) valid submission. The
      timestamp of the earliest submission with that score is kept.
    * A player is listed only with at least MIN_VALID_SUBMISSIONS valid
      submissions.
    * Players are sorted by score descending, then best-submission timestamp
      ascending, then case-folded name ascending.
    * Ranks use competition ranking ("1, 2, 2, 4"): equal scores share a
      rank, and the next rank equals its 1-based position in the list.
    * Ranks are computed before truncation to at most `top` entries.
"""

from dataclasses import dataclass
from typing import Iterable

MIN_VALID_SUBMISSIONS = 3


@dataclass(slots=True)
class _PlayerRecord:
    count: int                 # number of valid (non-negative, non-banned) submissions
    display: str               # spelling from the earliest valid submission
    display_key: tuple         # (timestamp, input_index) of the display spelling
    best_key: tuple            # (-points, timestamp) of the best submission


def _fold(name: str) -> str:
    """Return the Unicode case-folded identity of a name."""
    return name.casefold()


def _normalize_banned(banned: Iterable[str]) -> frozenset:
    """Fold every banned name. Never mutates the caller's collection."""
    return frozenset(_fold(name) for name in banned)


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Build a ranked leaderboard from (player, points, timestamp) submissions.

    Returns at most `top` dicts with keys "rank", "player", and "points".
    Raises ValueError if `top` is negative.
    """
    if top < 0:
        raise ValueError("top must be non-negative")

    banned_keys = _normalize_banned(banned)
    records: dict[str, _PlayerRecord] = {}

    for index, (name, points, timestamp) in enumerate(submissions):
        if points < 0:
            continue  # cheating submissions are dropped entirely

        key = _fold(name)
        if key in banned_keys:
            continue  # banned players are excluded completely

        display_key = (timestamp, index)
        best_key = (-points, timestamp)

        record = records.get(key)
        if record is None:
            records[key] = _PlayerRecord(
                count=1,
                display=name,
                display_key=display_key,
                best_key=best_key,
            )
            continue

        record.count += 1
        if display_key < record.display_key:
            record.display = name
            record.display_key = display_key
        if best_key < record.best_key:
            record.best_key = best_key

    eligible = [
        (key, record)
        for key, record in records.items()
        if record.count >= MIN_VALID_SUBMISSIONS
    ]

    # best_key[0] is -score, so ascending order is score descending.
    eligible.sort(
        key=lambda item: (item[1].best_key[0], item[1].best_key[1], item[0])
    )

    ranked: list[dict] = []
    previous_score = None
    rank = 0
    for position, (_, record) in enumerate(eligible, start=1):
        score = -record.best_key[0]
        if score != previous_score:
            rank = position
            previous_score = score
        ranked.append({"rank": rank, "player": record.display, "points": score})

    return ranked[:top]
