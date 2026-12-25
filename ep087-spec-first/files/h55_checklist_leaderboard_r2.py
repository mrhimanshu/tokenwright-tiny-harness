def leaderboard(submissions: list[tuple[str, int, float]], banned=frozenset(), top: int = 10) -> list[dict]:
    banned_keys = {str(name).casefold() for name in banned}

    records = {}  # casefolded name -> aggregate for that player
    for player, points, ts in submissions:
        if points < 0:
            continue  # cheating: drop entirely
        key = player.casefold()
        if key in banned_keys:
            continue  # banned: leave out completely

        rec = records.get(key)
        if rec is None:
            rec = {"count": 0, "display": player, "first_ts": ts,
                   "best": points, "best_ts": ts}
            records[key] = rec

        rec["count"] += 1

        if ts < rec["first_ts"]:
            rec["first_ts"] = ts
            rec["display"] = player

        if points > rec["best"] or (points == rec["best"] and ts < rec["best_ts"]):
            rec["best"] = points
            rec["best_ts"] = ts

    rows = [
        (key, rec)
        for key, rec in records.items()
        if rec["count"] >= 3
    ]
    rows.sort(key=lambda item: (-item[1]["best"], item[1]["best_ts"], item[0]))

    ranked = []
    prev_score = None
    prev_rank = 0
    for position, (_, rec) in enumerate(rows, start=1):
        score = rec["best"]
        if score == prev_score:
            rank = prev_rank
        else:
            rank = position
        ranked.append({"rank": rank, "player": rec["display"], "points": score})
        prev_score = score
        prev_rank = rank

    if top <= 0:
        return []
    return ranked[:top]
