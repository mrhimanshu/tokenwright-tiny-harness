import ledger.money as money
def _f():
  for n in dir(money):
    l = n.lower()
    if not n.startswith('_') and ('loan' in l or 'amort' in l or 'payment' in l or 'schedule' in l) and callable(getattr(money, n)):
      return getattr(money, n)
  raise AssertionError('no loan function')
def _p(*a):
  r = _f()(*a)
  return [x['payment'] if isinstance(x, dict) and 'payment' in x else (x[0] if isinstance(x, (tuple, list)) else x) for x in r]
def test_ints():
  p = _p(100000, 600, 12); assert len(p) == 12 and all(type(x) is int for x in p), p
def test_standard_payment():
  # 1,000.00 at 6%/yr over 12 months: 86.07 a month
  p = _p(100000, 600, 12); assert all(abs(x - 8607) <= 1 for x in p[:-1]), p
def test_total():
  p = _p(100000, 600, 12); assert 103270 <= sum(p) <= 103290, sum(p)
def test_zero_rate():
  p = _p(100000, 0, 3); assert sum(p) == 100000 and len(p) == 3, p
def test_long_loan():
  # 250,000.00 at 4.5% over 360 months: 1,266.71 a month
  p = _p(25000000, 450, 360); assert len(p) == 360 and all(abs(x - 126671) <= 1 for x in p[:-1]), p[:3]
