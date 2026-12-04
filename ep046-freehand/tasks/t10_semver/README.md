# semverlite
Implement `satisfies(version, range)` and `max_satisfying(versions, range)` in `semverlite/core.py`.
There are no tests in this folder: a hidden test suite will grade it against this spec.

Versions: `MAJOR.MINOR.PATCH` with an optional prerelease `-tag` (dot-separated identifiers, e.g. `1.2.3-beta.2`).
A leading `v` or `=` and surrounding spaces are allowed (`v1.2.3`). Invalid versions make `satisfies` return False.

Precedence: compare major, minor, patch numerically; a prerelease version is LOWER than the same version without one.
Prerelease identifiers compare left to right: numeric ones numerically, alphanumeric ones in ASCII order, numeric < alphanumeric,
and if all shared identifiers are equal, the version with more identifiers is higher (`1.0.0-alpha < 1.0.0-alpha.1`).

Ranges:
- Comparators: `>`, `>=`, `<`, `<=`, `=` or none (exact). Space-separated comparators are ANDed: `>=1.2.0 <2.0.0`.
- `||` ORs comparator sets: `1.x || >=3.0.0`.
- X-ranges: `*`, `x`, `X` or missing parts are wildcards: `1.x` = `>=1.0.0 <2.0.0-0`, `1.2` = `>=1.2.0 <1.3.0-0`, `*` or `` (empty) = any.
- Tilde: `~1.2.3` = `>=1.2.3 <1.3.0-0`; `~1.2` = `>=1.2.0 <1.3.0-0`; `~1` = `>=1.0.0 <2.0.0-0`.
- Caret: `^1.2.3` = `>=1.2.3 <2.0.0-0`; `^0.2.3` = `>=0.2.3 <0.3.0-0`; `^0.0.3` = `>=0.0.3 <0.0.4-0`; `^1.x` = `>=1.0.0 <2.0.0-0`;
  `^0.x` = `>=0.0.0 <1.0.0-0`.
- Hyphen: `1.2.3 - 2.3.4` = `>=1.2.3 <=2.3.4`; a partial upper bound is an x-range: `1.2.3 - 2.3` = `>=1.2.3 <2.4.0-0`.
- Prerelease rule: a version WITH a prerelease tag only satisfies a comparator set if at least one comparator in that set has the
  same `MAJOR.MINOR.PATCH` and itself has a prerelease tag (so `1.2.4-beta` does NOT satisfy `>=1.2.3`, but `1.2.3-beta.3`
  satisfies `>=1.2.3-beta.2`). The `-0` upper bounds produced by desugaring do not count for this rule.
- `max_satisfying(versions, range)` returns the highest version string (as given) that satisfies the range, or None.
