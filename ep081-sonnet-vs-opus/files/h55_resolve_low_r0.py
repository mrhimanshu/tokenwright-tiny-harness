import re

# RFC 3986 Appendix B regex. Groups: 2=scheme, 4=authority, 5=path,
# 7=query, 9=fragment. Undefined components are None; empty ones are "".
_URI_RE = re.compile(
    r"^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?",
    re.DOTALL,
)


def _parse(uri: str):
    m = _URI_RE.match(uri)
    # The pattern can match any string, so m is never None.
    return {
        "scheme": m.group(2),
        "authority": m.group(4),
        "path": m.group(5),
        "query": m.group(7),
        "fragment": m.group(9),
    }


def _remove_dot_segments(path: str) -> str:
    # RFC 3986 section 5.2.4
    inp = path
    out = ""
    while inp:
        if inp.startswith("../"):
            inp = inp[3:]
        elif inp.startswith("./"):
            inp = inp[2:]
        elif inp.startswith("/./"):
            inp = "/" + inp[3:]
        elif inp == "/.":
            inp = "/"
        elif inp.startswith("/../"):
            inp = "/" + inp[4:]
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
            if inp.startswith("/"):
                idx = inp.find("/", 1)
            else:
                idx = inp.find("/")
            if idx < 0:
                idx = len(inp)
            out += inp[:idx]
            inp = inp[idx:]
    return out


def _merge(base: dict, ref_path: str) -> str:
    # RFC 3986 section 5.2.3
    if base["authority"] is not None and base["path"] == "":
        return "/" + ref_path
    idx = base["path"].rfind("/")
    if idx < 0:
        return ref_path
    return base["path"][: idx + 1] + ref_path


def resolve(base: str, ref: str) -> str:
    """Resolve URI reference `ref` against absolute base URI `base`
    per RFC 3986 section 5.2 (strict parser)."""
    b = _parse(base)
    r = _parse(ref)

    # 5.2.2 Transform references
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
                t_query = r["query"] if r["query"] is not None else b["query"]
            else:
                if r["path"].startswith("/"):
                    t_path = _remove_dot_segments(r["path"])
                else:
                    t_path = _remove_dot_segments(_merge(b, r["path"]))
                t_query = r["query"]
            t_authority = b["authority"]
        t_scheme = b["scheme"]
    t_fragment = r["fragment"]

    # 5.3 Component recomposition
    result = []
    if t_scheme is not None:
        result.append(t_scheme + ":")
    if t_authority is not None:
        result.append("//" + t_authority)
    result.append(t_path)
    if t_query is not None:
        result.append("?" + t_query)
    if t_fragment is not None:
        result.append("#" + t_fragment)
    return "".join(result)
