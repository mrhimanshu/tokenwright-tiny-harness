import re
def password_ok(password, username):
    p = password
    if not 12 <= len(p) <= 64: return False
    if not any(ch.isalpha() for ch in p) or not any(ch.isdigit() for ch in p): return False
    if len(username) >= 3 and username.lower() in p.lower(): return False
    if re.search(r"(.)\1\1", p): return False
    if p.lower() in ("password1234", "qwerty123456", "letmein12345"): return False
    return True
