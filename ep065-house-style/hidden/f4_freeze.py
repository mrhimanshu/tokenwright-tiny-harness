from ledger.accounts import Account
def _find(obj, want):
  for n in dir(obj):
    l = n.lower().replace('_','')
    if n.startswith('_') or not callable(getattr(obj, n)): continue
    if want == 'un' and ('unfreeze' in l or 'thaw' in l): return getattr(obj, n)
    if want == 'fr' and 'freeze' in l and 'unfreeze' not in l: return getattr(obj, n)
  raise AssertionError('no method ' + want)
def _raises(fn, *a):
  try: fn(*a)
  except Exception: return True
  return False
def test_frozen_refuses():
  a = Account('a1','Ana'); a.deposit(500); _find(a,'fr')()
  assert _raises(a.deposit, 100) and _raises(a.withdraw, 100) and a.balanceCents == 500
def test_unfreeze():
  a = Account('a1','Ana'); a.deposit(500); _find(a,'fr')(); _find(a,'un')()
  a.deposit(100); a.withdraw(50); assert a.balanceCents == 550
