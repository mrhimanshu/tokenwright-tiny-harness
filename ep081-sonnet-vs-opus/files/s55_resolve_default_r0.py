import re

_URI_RE = re.compile(r'^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?', re.DOTALL)


def _parse(uri):
    m = _URI_RE.match(uri)
    return m.group(2), m.group(4), m.group(5), m.group(7), m.group(9)


def _remove_dot_segments(path):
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
            i = out.rfind("/")
            out = out[:i] if i >= 0 else ""
        elif inp == "/..":
            inp = "/"
            i = out.rfind("/")
            out = out[:i] if i >= 0 else ""
        elif inp == "." or inp == "..":
            inp = ""
        else:
            start = 1 if inp.startswith("/") else 0
            i = inp.find("/", start)
            if i < 0:
                i = len(inp)
            out += inp[:i]
            inp = inp[i:]
    return out


def _merge(base_authority, base_path, ref_path):
    if base_authority is not None and base_path == "":
        return "/" + ref_path
    i = base_path.rfind("/")
    if i >= 0:
        return base_path[:i + 1] + ref_path
    return ref_path


def resolve(base: str, ref: str) -> str:
    bs, ba, bp, bq, _bf = _parse(base)
    rs, ra, rp, rq, rf = _parse(ref)

    if rs is not None:
        ts, ta, tp, tq = rs, ra, _remove_dot_segments(rp), rq
    else:
        if ra is not None:
            ta, tp, tq = ra, _remove_dot_segments(rp), rq
        else:
            if rp == "":
                tp = bp
                tq = rq if rq is not None else bq
            else:
                if rp.startswith("/"):
                    tp = _remove_dot_segments(rp)
                else:
                    tp = _remove_dot_segments(_merge(ba, bp, rp))
                tq = rq
            ta = ba
        ts = bs
    tf = rf

    result = ""
    if ts is not None:
        result += ts + ":"
    if ta is not None:
        result += "//" + ta
    result += tp
    if tq is not None:
        result += "?" + tq
    if tf is not None:
        result += "#" + tf
    return result
