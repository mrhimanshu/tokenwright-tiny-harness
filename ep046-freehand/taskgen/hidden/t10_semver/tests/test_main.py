from semverlite import satisfies as S, max_satisfying as M


def test_exact_and_v():
    assert S("1.2.3", "1.2.3") and S("v1.2.3", "=1.2.3") and S(" 1.2.3 ", "1.2.3") and not S("1.2.4", "1.2.3")

def test_invalid():
    assert not S("1.2", ">=1.0.0") and not S("a.b.c", "*") and not S("1.2.3.4", "*")

def test_and():
    assert S("1.5.0", ">=1.2.0 <2.0.0") and not S("2.0.0", ">=1.2.0 <2.0.0")

def test_or():
    assert S("1.9.9", "1.x || >=3.0.0") and S("3.1.0", "1.x || >=3.0.0") and not S("2.5.0", "1.x || >=3.0.0")

def test_xranges():
    assert S("1.0.0", "1.x") and S("1.99.0", "1") and not S("2.0.0", "1.x") and S("1.2.9", "1.2") and not S("1.3.0", "1.2.x")
    assert S("0.0.1", "*") and S("9.9.9", "") and S("3.0.0", "X")

def test_tilde():
    assert S("1.2.9", "~1.2.3") and not S("1.3.0", "~1.2.3") and not S("1.2.2", "~1.2.3")
    assert S("1.9.0", "~1") and not S("2.0.0", "~1") and S("1.2.0", "~1.2")

def test_caret():
    assert S("1.9.9", "^1.2.3") and not S("2.0.0", "^1.2.3") and not S("1.2.2", "^1.2.3")
    assert S("0.2.9", "^0.2.3") and not S("0.3.0", "^0.2.3")
    assert S("0.0.3", "^0.0.3") and not S("0.0.4", "^0.0.3")
    assert S("1.4.0", "^1.x") and S("0.9.0", "^0.x") and not S("1.0.0", "^0.x")

def test_hyphen():
    assert S("2.3.4", "1.2.3 - 2.3.4") and not S("2.3.5", "1.2.3 - 2.3.4") and S("1.2.3", "1.2.3 - 2.3.4")
    assert S("2.3.9", "1.2.3 - 2.3") and not S("2.4.0", "1.2.3 - 2.3")

def test_precedence_prerelease():
    assert S("1.0.0-alpha.1", ">1.0.0-alpha") and S("1.0.0-beta", ">1.0.0-alpha.1") and S("1.0.0-beta.11", ">1.0.0-beta.2")
    assert S("1.0.0-rc.1", ">1.0.0-beta.11") and S("1.0.0", ">1.0.0-rc.1") and not S("1.0.0-rc.1", ">=1.0.0-rc.2")
    assert S("1.0.0-alpha.beta", ">1.0.0-alpha.1")

def test_prerelease_excluded():
    assert not S("1.2.4-beta", ">=1.2.3") and not S("1.3.0-0", "^1.2.3") and not S("2.0.0-rc.1", "*")
    assert not S("1.2.4-beta", "1.2.3 - 2.0.0")

def test_prerelease_included():
    assert S("1.2.3-beta.3", ">=1.2.3-beta.2") and S("1.2.3-beta.3", "^1.2.3-beta.2") and not S("1.2.4-beta.3", "^1.2.3-beta.2")
    assert S("1.2.3-beta.3", "1.2.3-beta.2 - 1.3.0")

def test_max():
    vs = ["1.2.3", "v1.4.0", "1.4.1-rc.1", "2.0.0", "0.9.0"]
    assert M(vs, "^1.2.0") == "v1.4.0" and M(vs, ">=3.0.0") is None and M(vs, "*") == "2.0.0"
    assert M(["1.0.0-rc.1", "1.0.0-rc.10", "1.0.0-rc.2"], ">=1.0.0-rc.1") == "1.0.0-rc.10"
