import importlib, os
from ledger.accounts import Account
def _f():
  import inspect
  cands = []
  for m in ['ledger.' + x[:-3] for x in os.listdir('ledger') if x.endswith('.py') and x != '__init__.py']:
    mod = importlib.import_module(m)
    for n in dir(mod):
      f = getattr(mod, n)
      if 'late' in n.lower() and inspect.isfunction(f) and len(inspect.signature(f).parameters) >= 2:
        cands.append((0 if ('apply' in n.lower() or 'charge' in n.lower()) else 1, n, f))
  if cands:
    return sorted(cands, key=lambda c: c[:2])[0][2], None
  ms = sorted([n for n in dir(Account) if 'late' in n.lower()], key=lambda n: 0 if ('apply' in n.lower() or 'charge' in n.lower()) else 1)
  if ms:
    return None, ms[0]
  raise AssertionError('no late fee function')
def _apply(a, days):
  fn, meth = _f()
  return fn(a, days) if fn else getattr(a, meth)(days)
def _acc():
  a = Account('a1', 'Ana'); a.deposit(5000); return a
def test_three_days():
  a = _acc(); r = _apply(a, 3); assert a.balanceCents == 4925, a.balanceCents
def test_cap():
  a = _acc(); _apply(a, 50); assert a.balanceCents == 4000, a.balanceCents
def test_returns_cents_int():
  a = _acc(); r = _apply(a, 3); assert r == 75 and type(r) is int, r
def test_negative_refused():
  a = _acc()
  try: _apply(a, -1)
  except Exception: assert a.balanceCents == 5000; return
  assert False
