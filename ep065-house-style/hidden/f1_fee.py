from ledger.bank import Bank
def _m(obj, *keys):
  for n in dir(obj):
    if not n.startswith('_') and all(k in n.lower().replace('_','') for k in keys) and callable(getattr(obj, n)):
      return getattr(obj, n)
  raise AssertionError('no method ' + str(keys))
def _bank():
  b = Bank(); b.openAccount('a1','Ana').deposit(1000); b.openAccount('b2','Ben').deposit(100); b.openAccount('c3','Cy').deposit(500)
  return b
def test_skipped_returned():
  b = _bank(); r = _m(b, 'fee')(500)
  assert set(r) == {'b2'}, r
def test_balances():
  b = _bank(); _m(b, 'fee')(500)
  assert b.getAccount('a1').balanceCents == 500
  assert b.getAccount('b2').balanceCents == 100
  assert b.getAccount('c3').balanceCents == 0
def test_none_skipped():
  b = _bank(); r = _m(b, 'fee')(100)
  assert not r and b.getAccount('b2').balanceCents == 0
