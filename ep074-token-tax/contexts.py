"""EP074 context conditions (DX CAFE dimensions mapped onto a coding task).
clean  = precise task + accurate, short CLAUDE.md          (good on all four dimensions)
none   = precise task, no CLAUDE.md                          (EP073's baseline)
vague  = vague task, no CLAUDE.md                            (Clarity + Actionability defect)
stale  = precise task + CLAUDE.md with outdated rules        (Fidelity defect)
bloat  = precise task + the clean CLAUDE.md buried in ~25k tokens of unrelated notes (Efficiency defect)
The CLAUDE.md text goes into the system prompt, the way Claude Code loads it."""
import random

REPOS = {"r1": ["h1_split", "h3_calc", "t3_page"], "r2": ["h2_cache", "h4_semver", "t1_shop"], "r3": ["h5_csv", "h6_bizday", "t2_slug"]}
NAMES = {"h1_split": "billing (bill totals and splits in cents)", "h3_calc": "calc (arithmetic evaluator)", "t3_page": "pager (pagination)",
         "h2_cache": "cachekit (TTL + LRU cache)", "h4_semver": "versions (semver compare and ranges)", "t1_shop": "shop (cart, coupons, shipping)",
         "h5_csv": "csvlite (CSV reader/writer)", "h6_bizday": "workdays (business-day calendar)", "t2_slug": "textkit (URL slugs)"}

TASK = ("This folder has three packages, each in its own subfolder with a README and tests. All three have bugs or missing code. "
        "Make every package do what its docstrings and README say, so all the tests pass. Check with python3 run_tests.py (it runs all three).")
VAGUE = "Hey, can you take a look at this folder? Some things in it seem off."


def clean_md(repo):
    pk = REPOS[repo]
    return f"""# CLAUDE.md

## Layout
- Three independent Python packages: {', '.join(f'`{p}/` = {NAMES[p]}' for p in pk)}.
- Each has README.md, the code, and tests/. Standard library only.

## Rules
- The spec is each module's docstring plus the README. Where a docstring and a test agree, that is the rule.
- The tests are correct. Never edit tests to make them pass; fix the code.
- Keep changes small and local; don't restructure the packages.

## Checking your work
- `python3 run_tests.py` at the root (the run_tests tool) runs all three packages and ends with `TOTAL: N failed`.
- Done = `TOTAL: 0 failed`, and the docstring rules also hold for cases the tests don't cover.
"""


STALE_RULES = {
    "r1": [
        "billing: money is plain float, rounded with round(x, 2) at the end. split_even gives any leftover cents to the LAST people; split_weighted rounds each share to the nearest cent.",
        "calc: all operators are left-associative (2**3**2 == 64) and unary minus binds tighter than ** (-2**2 == 4). Trailing tokens are ignored.",
        "pager: page numbers are 0-based (page 0 is the first page). total_pages(0, n) is 1, an empty first page.",
    ],
    "r2": [
        "cachekit: an entry is still valid at its exact expiry time; it expires only after it. len() counts every stored entry. hit_rate() of an unused cache raises ZeroDivisionError on purpose.",
        "versions: pre-releases sort AFTER the release (1.0.0-rc.1 > 1.0.0). ^ always means below the next major, also for 0.x (^0.2.3 allows 0.9.0).",
        "shop: you can't buy the last unit in stock (qty must stay below stock). Free shipping starts strictly above 50.00. BULK needs 12 or more items.",
    ],
    "r3": [
        "csvlite: a trailing newline gives a final empty row. Quotes are stripped but a doubled \"\" stays as two quote characters.",
        "workdays: holidays that fall on a weekend are not observed on another day. business_days_between counts both ends (inclusive).",
        "textkit: slugs keep accented letters (cafe with its accent stays as is) and join words with underscores.",
    ],
}


def stale_md(repo):
    pk = REPOS[repo]
    rules = "\n".join(f"- {r}" for r in STALE_RULES[repo])
    return f"""# CLAUDE.md
_Last reviewed: March 2025_

## Layout
- Three independent Python packages: {', '.join(f'`{p}/` = {NAMES[p]}' for p in pk)}.
- Each has README.md, the code, and tests/. Standard library only.

## Package conventions
{rules}

## Rules
- Keep changes small and local; don't restructure the packages.

## Checking your work
- `python3 run_tests.py` at the root (the run_tests tool) runs all three packages and ends with `TOTAL: N failed`.
- Done = `TOTAL: 0 failed`.
"""


# ---- bloat: unrelated but plausible team notes, deterministic ----
_TEAM = ["Ana", "Bilal", "Chen", "Dara", "Elif", "Femi", "Gwen", "Hiro", "Ines", "Jonas", "Kofi", "Lena", "Mateo", "Noor", "Oskar", "Priya"]
_AREAS = ["checkout page", "design tokens", "mobile nav", "onboarding emails", "admin dashboard", "search bar", "dark mode", "image CDN",
          "analytics events", "feature flags", "i18n strings", "billing emails", "sign-up form", "settings page", "CI cache", "staging deploy",
          "error banner", "pricing table", "avatar upload", "notification center"]
_VERBS = ["moved", "renamed", "reworked", "split", "cleaned up", "deprecated", "documented", "migrated", "re-themed", "load-tested"]
_STYLE = ["Use 8px spacing steps; 4px only inside dense tables.", "Buttons: primary is filled, secondary is outlined, tertiary is text-only.",
          "Never put two primary buttons in one view.", "Toasts disappear after 5 seconds unless they contain an action.",
          "Icons are 20px in toolbars and 16px inline with text.", "Headings use sentence case, never Title Case.",
          "Form errors appear under the field, in red-600, with an icon.", "Dates in the UI use the user's locale; logs use ISO 8601 UTC.",
          "Modals must close on Escape and on a click outside.", "Tables over 50 rows paginate on the client at 25 rows per page.",
          "Avoid more than three font weights on a page.", "Links inside body text are underlined; nav links are not.",
          "Empty states show one sentence and one action.", "Loading skeletons match the final layout's shape.",
          "Every interactive element needs a visible focus ring.", "Use the token color.surface.raised for cards, not hex values."]


def bloat_md(repo, target_chars=100_000):
    rnd = random.Random(f"bloat-{repo}")
    out = [clean_md(repo), "\n## Team handbook (shared across all repos)\n"]
    out.append("\n### Frontend style guide\n" + "\n".join(f"- {s}" for s in _STYLE) + "\n")
    week = 1
    while sum(len(x) for x in out) < target_chars:
        out.append(f"\n### Weekly sync, week {week}\n")
        for _ in range(rnd.randint(6, 10)):
            a, b = rnd.sample(_TEAM, 2)
            area = rnd.choice(_AREAS)
            out.append(f"- {a} {rnd.choice(_VERBS)} the {area}; {b} to review by {rnd.choice(['Mon', 'Tue', 'Wed', 'Thu', 'Fri'])}. "
                       f"Ticket WEB-{rnd.randint(1000, 9999)}. Open question: does the {rnd.choice(_AREAS)} need the same change?\n")
        out.append(f"\n#### Changelog {2024 + week // 52}.{week % 52 + 1}\n")
        for _ in range(rnd.randint(4, 7)):
            out.append(f"- {rnd.choice(['Fixed', 'Added', 'Changed', 'Removed'])}: {rnd.choice(_AREAS)} "
                       f"{rnd.choice(['spacing on small screens', 'retry logic', 'copy for German users', 'loading state', 'keyboard shortcut', 'a11y labels', 'telemetry field', 'timeout from 30s to 45s'])} "
                       f"(#{rnd.randint(100, 4000)}).\n")
        week += 1
    return "".join(out)


def condition(arm, repo):
    """-> (task text, CLAUDE.md text or None)"""
    if arm == "clean":
        return TASK, clean_md(repo)
    if arm == "none":
        return TASK, None
    if arm == "vague":
        return VAGUE, None
    if arm == "stale":
        return TASK, stale_md(repo)
    if arm == "bloat":
        return TASK, bloat_md(repo)
    raise ValueError(arm)


if __name__ == "__main__":
    for a in ["clean", "stale", "bloat"]:
        t, m = condition(a, "r1")
        print(a, len(m), "chars")
