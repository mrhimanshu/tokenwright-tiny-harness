"""Leaderboard computation for raw (player, points, timestamp) submissions.

Standard library only. Pure function: inputs are read and never mutated.

Rules:
- Player names are matched case-insensitively (str.casefold). The display
  spelling is taken from the player's earliest valid submission, with ties on
  timestamp broken by input order.
- Negative-point submissions are discarded before anything else.
- Banned names (case-insensitive) are removed entirely, before counting.
- A player's score is their best single valid submission (max points).
- A player qualifies only with at least 3 valid submissions.
- Sort by score descending, then by the earliest timestamp at which that
  score was reached, then by folded name for full determinism.
- Ranks use competition ranking ("1, 2, 2, 4"); rank depends only on score.
- At most `top` entries are returned. Ranks are computed over the full
  qualifying field, so truncation never renumbers entries.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

MIN_VALID_SUBMISSIONS = 3


@dataclass
class _Aggregate:
    """Per-player running state, keyed by the case-folded name."""

    folded: str
    display: str
    display_key: tuple  # (timestamp, input_index) of the display spelling source
    valid_count: int
    best_points: int
    best_timestamp: float


def _fold(name: str) -> str:
    """Case-insensitive key. Whitespace is intentionally not stripped."""
    return name.casefold()


def _normalize_banned(banned: Optional[Iterable[str]]) -> frozenset:
    """Return a new frozenset of folded banned names. The input is not modified."""
    if banned is None:
        return frozenset()
    return frozenset(_fold(b) for b in banned)


def leaderboard(
    submissions: list[tuple[str, int, float]],
    banned=frozenset(),
    top: int = 10,
) -> list[dict]:
    """Return up to `top` ranked entries of the form {"rank", "player", "points"}.

    Args:
        submissions: Iterable of (player, points, timestamp) tuples. Not modified.
        banned: Names to exclude entirely, matched case-insensitively. Not modified.
        top: Maximum number of entries to return. Zero or negative yields [].

    Returns:
        A list of dicts ordered by rank (score descending, then earliest
        best-score timestamp). Equal scores share a rank, and the next rank
        skips, e.g. 1, 1, 3.
    """
    if top <= 0:
        return []

    banned_folded = _normalize_banned(banned)
    aggregates: dict[str, _Aggregate] = {}

    for index, (name, points, ts) in enumerate(submissions):
        # Cheating submissions never count toward score or eligibility.
        if points < 0:
            continue

        folded = _fold(name)
        # Banned players are excluded before counting, so they affect no one.
        if folded in banned_folded:
            continue

        key = (ts, index)
        agg = aggregates.get(folded)
        if agg is None:
            aggregates[folded] = _Aggregate(
                folded=folded,
                display=name,
                display_key=key,
                valid_count=1,
                best_points=points,
                best_timestamp=ts,
            )
            continue

        agg.valid_count += 1

        # Display spelling comes from the earliest valid submission.
        if key < agg.display_key:
            agg.display = name
            agg.display_key = key

        # Best score is the maximum; its timestamp is the earliest that reached it.
        if points > agg.best_points:
            agg.best_points = points
            agg.best_timestamp = ts
        elif points == agg.best_points and ts < agg.best_timestamp:
            agg.best_timestamp = ts

    qualifying = [a for a in aggregates.values() if a.valid_count >= MIN_VALID_SUBMISSIONS]
    qualifying.sort(key=lambda a: (-a.best_points, a.best_timestamp, a.folded))

    # Competition ranking. A rank depends only on earlier positions, so
    # stopping once `top` entries exist still yields correct ranks.
    entries: list[dict] = []
    rank = 0
    prev_points = None
    for position, agg in enumerate(qualifying, start=1):
        if agg.best_points != prev_points:
            rank = position
            prev_points = agg.best_points
        entries.append(
            {"rank": rank, "player": agg.display, "points": agg.best_points}
        )
        if len(entries) == top:
            break

    return entries
