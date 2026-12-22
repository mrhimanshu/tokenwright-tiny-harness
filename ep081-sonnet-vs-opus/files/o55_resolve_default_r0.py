"""RFC 3986 section 5.2 reference resolution, strict parser.

The base and reference are split with the Appendix B regular expression
(5.2.1). An empty component is kept distinct from an undefined one: an
undefined component is represented as ``None``.
"""

import re

__all__ = ["resolve"]

# Appendix B regular expression.
_URI_RE = re.compile(r"^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?")


def _parse(uri: str):
    m = _URI_RE.match(uri)
    # The regex always matches. Optional groups that did not take part in
    # the match are None, which marks the component as undefined.
    scheme = m.group(2)
    authority = m.group(4) if m.group(3) is not None else None
    path = m.group(5) or ""
    query = m.group(7) if m.group(6) is not None else None
    fragment = m.group(9) if m.group(8) is not None else None
    return scheme, authority, path, query, fragment


def _remove_last_segment(output: str) -> str:
    # Remove the last segment and its preceding "/" (if any).
    idx = output.rfind("/")
    return output[:idx] if idx >= 0 else ""


def _remove_dot_segments(path: str) -> str:
    inp = path
    out = ""
    while inp:
        # A
        if inp.startswith("../"):
            inp = inp[3:]
        elif inp.startswith("./"):
            inp = inp[2:]
        # B
        elif inp.startswith("/./"):
            inp = "/" + inp[3:]
        elif inp == "/.":
            inp = "/"
        # C
        elif inp.startswith("/../"):
            inp = "/" + inp[4:]
            out = _remove_last_segment(out)
        elif inp == "/..":
            inp = "/"
            out = _remove_last_segment(out)
        # D
        elif inp == "." or inp == "..":
            inp = ""
        # E: move the first path segment, including any initial "/".
        else:
            start = 1 if inp.startswith("/") else 0
            idx = inp.find("/", start)
            if idx < 0:
                out += inp
                inp = ""
            else:
                out += inp[:idx]
                inp = inp[idx:]
    return out


def _merge(base_authority, base_path: str, ref_path: str) -> str:
    if base_authority is not None and base_path == "":
        return "/" + ref_path
    idx = base_path.rfind("/")
    if idx < 0:
        return ref_path
    return base_path[: idx + 1] + ref_path


def resolve(base: str, ref: str) -> str:
    b_scheme, b_auth, b_path, b_query, _b_frag = _parse(base)
    r_scheme, r_auth, r_path, r_query, r_frag = _parse(ref)

    # 5.2.2 Transform References (strict).
    if r_scheme is not None:
        t_scheme = r_scheme
        t_auth = r_auth
        t_path = _remove_dot_segments(r_path)
        t_query = r_query
    else:
        if r_auth is not None:
            t_auth = r_auth
            t_path = _remove_dot_segments(r_path)
            t_query = r_query
        else:
            if r_path == "":
                t_path = b_path
                t_query = r_query if r_query is not None else b_query
            else:
                if r_path.startswith("/"):
                    t_path = _remove_dot_segments(r_path)
                else:
                    t_path = _remove_dot_segments(_merge(b_auth, b_path, r_path))
                t_query = r_query
            t_auth = b_auth
        t_scheme = b_scheme
    t_frag = r_frag

    # 5.3 Component Recomposition.
    result = []
    if t_scheme is not None:
        result.append(t_scheme)
        result.append(":")
    if t_auth is not None:
        result.append("//")
        result.append(t_auth)
    result.append(t_path)
    if t_query is not None:
        result.append("?")
        result.append(t_query)
    if t_frag is not None:
        result.append("#")
        result.append(t_frag)
    return "".join(result)
