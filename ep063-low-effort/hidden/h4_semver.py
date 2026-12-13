from versions.semver import compare, satisfies, max_satisfying

def test_h_pre_numeric(): assert compare("1.0.0-alpha.2", "1.0.0-alpha.10") == -1
def test_h_pre_num_lt_alpha(): assert compare("1.0.0-1", "1.0.0-alpha") == -1
def test_h_pre_longer(): assert compare("1.0.0-alpha", "1.0.0-alpha.1") == -1
def test_h_semver_chain():
    v = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0"]
    assert all(compare(a, b) == -1 for a, b in zip(v, v[1:]))
def test_h_build_ignored(): assert compare("1.0.0+abc", "1.0.0+xyz") == 0
def test_h_caret_00(): assert satisfies("0.0.3", "^0.0.3") and not satisfies("0.0.4", "^0.0.3")
def test_h_tilde(): assert satisfies("1.2.9", "~1.2.3") and not satisfies("1.3.0", "~1.2.3")
def test_h_pre_excluded(): assert not satisfies("2.0.0-rc.1", ">=1.0.0")
def test_h_pre_same_tuple(): assert satisfies("1.2.3-beta.2", ">=1.2.3-beta.1")
def test_h_and(): assert satisfies("1.5.0", ">=1.2.0 <2.0.0") and not satisfies("2.0.0", ">=1.2.0 <2.0.0")
def test_h_max_pre(): assert max_satisfying(["1.0.0", "1.1.0-rc.1", "1.0.5"], "^1.0.0") == "1.0.5"
