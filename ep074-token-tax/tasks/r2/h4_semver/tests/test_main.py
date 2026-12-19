from versions.semver import compare, satisfies, max_satisfying

def test_numeric(): assert compare("1.10.0", "1.9.0") == 1
def test_prerelease_lower(): assert compare("1.0.0-rc.1", "1.0.0") == -1
def test_caret(): assert satisfies("1.9.9", "^1.2.3") and not satisfies("2.0.0", "^1.2.3")
def test_caret_zero(): assert not satisfies("0.3.0", "^0.2.3")
def test_max(): assert max_satisfying(["1.2.0", "1.10.0", "1.9.0", "2.0.0"], "^1.0.0") == "1.10.0"
