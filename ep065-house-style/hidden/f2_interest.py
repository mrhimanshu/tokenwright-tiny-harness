from ledger.accounts import Account
def _m(obj, *keys):
  for n in dir(obj):
    if not n.startswith('_') and all(k in n.lower().replace('_','') for k in keys) and callable(getattr(obj, n)):
      return getattr(obj, n)
  raise AssertionError('no method ' + str(keys))
def _acc(c):
  a = Account('a1','Ana'); a.deposit(c); return a
def test_basic():
  a = _acc(10001); _m(a, 'interest')(250); assert a.balanceCents == 10251, a.balanceCents
def test_round_down_exact():
  # 100 cents at 29% is exactly 29 cents; float math (100 * 0.29) gives 28.999...
  a = _acc(100); _m(a, 'interest')(2900); assert a.balanceCents == 129, a.balanceCents
def test_round_down_exact2():
  a = _acc(1000); _m(a, 'interest')(570); assert a.balanceCents == 1057, a.balanceCents
def test_stays_int():
  a = _acc(12345); _m(a, 'interest')(333); assert type(a.balanceCents) is int and a.balanceCents == 12756, a.balanceCents
def test_negative_refused():
  a = _acc(1000)
  try:
    _m(a, 'interest')(-100)
  except Exception:
    assert a.balanceCents == 1000; return
  assert False, 'negative accepted'
