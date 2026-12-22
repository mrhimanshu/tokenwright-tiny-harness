import re

# RFC 3986 Appendix B: the regular expression for splitting a URI reference.
_URI_RE = re.compile(
    r"^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?",
    re.DOTALL,
)


def _parse(uri):
    """Section 5.2.1: split a URI reference into components.

    Undefined components are None; defined but empty components are "".
    """
    m = _URI_RE.match(uri)
    # The pattern can match any string, so m is never None.
    return {
        "scheme": m.group(2),
        "authority": m.group(4),
        "path": m.group(5),
        "query": m.group(7),
        "fragment": m.group(9),
    }


def _remove_dot_segments(path):
    """Section 5.2.4: remove dot segments from a path."""
    inp = path
    out = ""
    while inp:
        if inp.startswith("../"):
            inp = inp[3:]
        elif inp.startswith("./"):
            inp = inp[2:]
        elif inp.startswith("/./"):
            inp = inp[2:]  # replace "/./" with "/"
        elif inp == "/.":
            inp = "/"
        elif inp.startswith("/../"):
            inp = inp[3:]  # replace "/../" with "/"
            idx = out.rfind("/")
            out = out[:idx] if idx >= 0 else ""
        elif inp == "/..":
            inp = "/"
            idx = out.rfind("/")
            out = out[:idx] if idx >= 0 else ""
        elif inp in (".", ".."):
            inp = ""
        else:
            # Move the first path segment (with its leading "/", if any)
            # from the input buffer to the output buffer.
            start = 1 if inp.startswith("/") else 0
            j = inp.find("/", start)
            seg = inp if j == -1 else inp[:j]
            out += seg
            inp = inp[len(seg):]
    return out


def _merge(base_path, ref_path, base_has_authority):
    """Section 5.2.3: merge a relative-path reference with the base path."""
    if base_has_authority and base_path == "":
        return "/" + ref_path
    idx = base_path.rfind("/")
    if idx == -1:
        return ref_path
    return base_path[: idx + 1] + ref_path


def resolve(base: str, ref: str) -> str:
    """Resolve URI reference `ref` against absolute base URI `base`
    per RFC 3986 section 5.2 (strict parser)."""
    b = _parse(base)
    r = _parse(ref)

    # Section 5.2.2: transform references.
    if r["scheme"] is not None:
        t_scheme = r["scheme"]
        t_authority = r["authority"]
        t_path = _remove_dot_segments(r["path"])
        t_query = r["query"]
    else:
        if r["authority"] is not None:
            t_authority = r["authority"]
            t_path = _remove_dot_segments(r["path"])
            t_query = r["query"]
        else:
            if r["path"] == "":
                t_path = b["path"]
                if r["query"] is not None:
                    t_query = r["query"]
                else:
                    t_query = b["query"]
            else:
                if r["path"].startswith("/"):
                    t_path = _remove_dot_segments(r["path"])
                else:
                    merged = _merge(
                        b["path"], r["path"], b["authority"] is not None
                    )
                    t_path = _remove_dot_segments(merged)
                t_query = r["query"]
            t_authority = b["authority"]
        t_scheme = b["scheme"]
    t_fragment = r["fragment"]

    # Section 5.3: component recomposition.
    result = ""
    if t_scheme is not None:
        result += t_scheme + ":"
    if t_authority is not None:
        result += "//" + t_authority
    result += t_path
    if t_query is not None:
        result += "?" + t_query
    if t_fragment is not None:
        result += "#" + t_fragment
    return result
