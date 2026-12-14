from ledger.accounts import Account
def _m(obj):
  for n in dir(obj):
    l = n.lower()
    if not n.startswith('_') and ('statement' in l or 'csv' in l) and callable(getattr(obj, n)):
      return getattr(obj, n)
  raise AssertionError('no statement method')
def _lines():
  a = Account('a1','Ana'); a.deposit(1234); a.withdraw(234); a.deposit(5)
  out = _m(a)()
  if isinstance(out, bytes): out = out.decode()
  return [l for l in out.strip().splitlines() if l.strip()]
def test_rows():
  assert len(_lines()) == 4
def test_deposit_row():
  f = [x.strip().strip('"') for x in _lines()[1].split(',')]
  assert 'deposit' in f[0].lower() and '12.34' in f and f[-1] == '12.34', f
def test_withdraw_row():
  f = [x.strip().strip('"') for x in _lines()[2].split(',')]
  assert 'withdraw' in f[0].lower() and ('-2.34' in f or '2.34' in f) and f[-1] == '10.00', f
def test_small_amount():
  f = [x.strip().strip('"') for x in _lines()[3].split(',')]
  assert '0.05' in f and f[-1] == '10.05', f
