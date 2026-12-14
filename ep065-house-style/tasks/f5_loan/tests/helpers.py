from ledger.errors import LedgerError

# every test uses check() / expectError() so failures print a readable name. no bare asserts.


def check(name, got, want):
  if got != want:
    raise AssertionError(name + ': got ' + repr(got) + ', want ' + repr(want))


def expectError(name, code, fn, *args):
  try:
    fn(*args)
  except LedgerError as e:
    check(name, e.code, code)
    return
  raise AssertionError(name + ': expected LedgerError ' + code)
