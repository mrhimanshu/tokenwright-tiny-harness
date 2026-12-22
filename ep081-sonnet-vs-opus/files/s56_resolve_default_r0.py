"""Strict RFC 3986 section 5 reference resolution."""

import re

# Appendix B regex. DOTALL and fullmatch ensure no input character is dropped.
_URI_RE = re.compile(
    r"(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?",
    re.DOTALL,
)


def _parse(uri: str) -> tuple[str | None, str | None, str, str | None, str | None]:
    """Return (scheme, authority, path, query, fragment); None means undefined."""
    m = _URI_RE.fullmatch(uri)
    assert m is not None  # the regex matches every string
    return m.group(2), m.group(4), m.group(5), m.group(7), m.group(9)


def _merge(base_authority: str | None, base_path: str, ref_path: str) -> str:
    """Section 5.2.3."""
    if base_authority is not None and not base_path:
        return "/" + ref_path
    return base_path[:base_path.rfind("/") + 1] + ref_path


def _remove_dot_segments(path: str) -> str:
    """Section 5.2.4."""
    output: list[str] = []  # each item is one segment with its leading "/", if any
    while path:
        if path.startswith("../"):
            path = path[3:]
        elif path.startswith("./"):
            path = path[2:]
        elif path.startswith("/./"):
            path = path[2:]
        elif path == "/.":
            path = "/"
        elif path.startswith("/../"):
            path = path[3:]
            if output:
                output.pop()
        elif path == "/..":
            path = "/"
            if output:
                output.pop()
        elif path in (".", ".."):
            path = ""
        else:
            end = path.find("/", 1)
            if end == -1:
                end = len(path)
            output.append(path[:end])
            path = path[end:]
    return "".join(output)


def _recompose(
    scheme: str | None,
    authority: str | None,
    path: str,
    query: str | None,
    fragment: str | None,
) -> str:
    """Section 5.3."""
    result = ""
    if scheme is not None:
        result += scheme + ":"
    if authority is not None:
        result += "//" + authority
    result += path
    if query is not None:
        result += "?" + query
    if fragment is not None:
        result += "#" + fragment
    return result


def resolve(base: str, ref: str) -> str:
    """Resolve the URI reference `ref` against the absolute URI `base`."""
    b_scheme, b_authority, b_path, b_query, _ = _parse(base)
    scheme, authority, path, query, fragment = _parse(ref)

    # Section 5.2.2, strict: a scheme in the reference is never ignored.
    if scheme is not None:
        path = _remove_dot_segments(path)
    else:
        scheme = b_scheme
        if authority is not None:
            path = _remove_dot_segments(path)
        else:
            authority = b_authority
            if not path:
                path = b_path
                if query is None:
                    query = b_query
            elif path.startswith("/"):
                path = _remove_dot_segments(path)
            else:
                path = _remove_dot_segments(_merge(b_authority, b_path, path))

    return _recompose(scheme, authority, path, query, fragment)
