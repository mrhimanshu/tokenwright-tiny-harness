import io, tokenize, re
def strip_code(code):
    """code with comments and string literals blanked (f-string braces kept as {...:...} marker if format spec)"""
    out = []
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except Exception:
        return code
    for t in toks:
        if t.type == tokenize.COMMENT: continue
        if t.type == tokenize.STRING:
            s = t.string
            if re.match(r"(?i)^[rb]*f", s):  # f-string: keep only the replacement fields
                out.append(" ".join(re.findall(r"\{[^{}]*\}", s)) or '""')
            else: out.append('""')
            continue
        if t.type == getattr(tokenize, "FSTRING_START", -1): continue
        out.append(t.string)
    return " ".join(out)
def banned_hits(code, pats):
    s = strip_code(code)
    return [p for p in pats if re.search(p, s, re.M)]
