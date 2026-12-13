"""Semantic versions (semver.org 2.0.0) and simple ranges.

Precedence: compare major, minor, patch numerically. A pre-release version has LOWER precedence than
the normal version (1.0.0-rc.1 < 1.0.0). Pre-release identifiers are compared dot by dot: numeric
identifiers numerically, alphanumeric ones in ASCII order, numeric < alphanumeric, and a longer list
wins if all earlier identifiers are equal (1.0.0-alpha < 1.0.0-alpha.1). Build metadata (+...) is ignored.

Ranges: space-separated comparators that must ALL match: >=1.2.0 <2.0.0, =1.0.0, ^1.2.3, ~1.2.3.
  ^1.2.3 := >=1.2.3 <2.0.0 ; ^0.2.3 := >=0.2.3 <0.3.0 ; ^0.0.3 := >=0.0.3 <0.0.4
  ~1.2.3 := >=1.2.3 <1.3.0
A pre-release version only satisfies a range if some comparator has a pre-release on the SAME
major.minor.patch (so 2.0.0-rc.1 does not satisfy >=1.0.0, but 1.2.3-beta.2 satisfies >=1.2.3-beta.1)."""
import re

PAT = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")


def parse(v):
    m = PAT.match(v.strip())
    if not m:
        raise ValueError(f"not a version: {v!r}")
    pre = m.group(4).split(".") if m.group(4) else []
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), pre


def _key(v):
    major, minor, patch, pre = parse(v)
    if not pre:
        return (major, minor, patch, 1, ())
    ids = tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in pre)
    return (major, minor, patch, 0, ids)


def compare(a, b):
    """-1, 0 or 1."""
    ka, kb = _key(a), _key(b)
    return (ka > kb) - (ka < kb)


def _expand(comp):
    if comp.startswith("^"):
        M, m, p, _ = parse(comp[1:])
        if M > 0:
            up = f"{M + 1}.0.0"
        elif m > 0:
            up = f"0.{m + 1}.0"
        else:
            up = f"0.0.{p + 1}"
        return [(">=", comp[1:]), ("<", up)]
    if comp.startswith("~"):
        M, m, p, _ = parse(comp[1:])
        return [(">=", comp[1:]), ("<", f"{M}.{m + 1}.0")]
    for op in (">=", "<=", ">", "<", "="):
        if comp.startswith(op):
            return [(op, comp[len(op):])]
    return [("=", comp)]


def satisfies(version, rng):
    comps = [c for part in rng.split() for c in _expand(part)]
    vM, vm, vp, vpre = parse(version)
    if vpre and not any(parse(v)[3] and parse(v)[:3] == (vM, vm, vp) for _, v in comps):
        return False
    for op, v in comps:
        c = compare(version, v)
        ok = {">=": c >= 0, "<=": c <= 0, ">": c > 0, "<": c < 0, "=": c == 0}[op]
        if not ok:
            return False
    return True


def max_satisfying(versions, rng):
    ok = [v for v in versions if satisfies(v, rng)]
    return max(ok, key=_key) if ok else None
