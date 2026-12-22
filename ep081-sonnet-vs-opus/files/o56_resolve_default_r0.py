import re
from typing import Optional, Tuple

# RFC 3986 Appendix B (DOTALL so the fragment group matches any character).
_URI_RE = re.compile(
    r"^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?",
    re.DOTALL,
)

_Parts = Tuple[Optional[str], Optional[str], str, Optional[str], Optional[str]]


def _parse(uri: str) -> _Parts:
    """Split into (scheme, authority, path, query, fragment); None = undefined."""
    m = _URI_RE.match(uri)
    assert m is not None  # the regex matches every string
    return m.group(2), m.group(4), m.group(5), m.group(7), m.group(9)


def _remove_dot_segments(path: str) -> str:
    """RFC 3986 section 5.2.4, using an index instead of re-slicing the input."""
    out = []  # each item is one segment including its leading "/", if any
    i = 0
    n = len(path)
    while i < n:
        # A: leading "../" or "./"
        if path.startswith("../", i):
            i += 3
        elif path.startswith("./", i):
            i += 2
        # B: "/./" or a final "/."
        elif path.startswith("/./", i):
            i += 2
        elif i == n - 2 and path.startswith("/.", i):
            out.append("/")
            break
        # C: "/../" or a final "/.."
        elif path.startswith("/../", i):
            i += 3
            if out:
                out.pop()
        elif i == n - 3 and path.startswith("/..", i):
            if out:
                out.pop()
            out.append("/")
            break
        # D: the remaining input is exactly "." or ".."
        elif (i == n - 1 and path[i] == ".") or (
            i == n - 2 and path.startswith("..", i)
        ):
            break
        # E: move the first segment to the output
        else:
            j = path.find("/", i + 1)
            if j == -1:
                j = n
            out.append(path[i:j])
            i = j
    return "".join(out)


def _merge(base_authority: Optional[str], base_path: str, ref_path: str) -> str:
    """RFC 3986 section 5.2.3."""
    if base_authority is not None and base_path == "":
        return "/" + ref_path
    return base_path[: base_path.rfind("/") + 1] + ref_path


def _recompose(
    scheme: Optional[str],
    authority: Optional[str],
    path: str,
    query: Optional[str],
    fragment: Optional[str],
) -> str:
    """RFC 3986 section 5.3."""
    result = []
    if scheme is not None:
        result.append(scheme + ":")
    if authority is not None:
        result.append("//" + authority)
    result.append(path)
    if query is not None:
        result.append("?" + query)
    if fragment is not None:
        result.append("#" + fragment)
    return "".join(result)


def resolve(base: str, ref: str) -> str:
    """Resolve ref against the absolute URI base (RFC 3986 section 5.2.2, strict)."""
    b_scheme, b_authority, b_path, b_query, _ = _parse(base)
    r_scheme, r_authority, r_path, r_query, r_fragment = _parse(ref)

    if r_scheme is not None:
        scheme = r_scheme
        authority = r_authority
        path = _remove_dot_segments(r_path)
        query = r_query
    else:
        scheme = b_scheme
        if r_authority is not None:
            authority = r_authority
            path = _remove_dot_segments(r_path)
            query = r_query
        else:
            authority = b_authority
            if r_path == "":
                path = b_path
                query = r_query if r_query is not None else b_query
            else:
                if r_path.startswith("/"):
                    path = _remove_dot_segments(r_path)
                else:
                    path = _remove_dot_segments(
                        _merge(b_authority, b_path, r_path)
                    )
                query = r_query

    return _recompose(scheme, authority, path, query, r_fragment)
