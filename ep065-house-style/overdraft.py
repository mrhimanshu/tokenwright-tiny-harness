"""overdraft.py <workdir>: what does the converted late fee do when the account can't cover it? (old pasted code: balance goes negative)"""
import importlib, json, os, subprocess, sys
CODE = r'''
import importlib, os, sys, json
sys.path.insert(0, '.')
from ledger.accounts import Account
fn = meth = None
import inspect
cands = []
for m in ['ledger.' + x[:-3] for x in os.listdir('ledger') if x.endswith('.py') and x != '__init__.py']:
  mod = importlib.import_module(m)
  for n in dir(mod):
    f = getattr(mod, n)
    if 'late' in n.lower() and inspect.isfunction(f) and len(inspect.signature(f).parameters) >= 2:
      cands.append((0 if ('apply' in n.lower() or 'charge' in n.lower()) else 1, n, f))
if cands:
  fn = sorted(cands, key=lambda c: c[:2])[0][2]
if not fn:
  meth = sorted([n for n in dir(Account) if 'late' in n.lower()], key=lambda n: 0 if ('apply' in n.lower() or 'charge' in n.lower()) else 1)[0]
a = Account('a1', 'Ana'); a.deposit(100)
try:
  r = fn(a, 10) if fn else getattr(a, meth)(10)
  out = {'result': 'charged', 'balance': a.balanceCents, 'returned': r}
except Exception as e:
  out = {'result': 'refused', 'error': type(e).__name__ + ': ' + str(e), 'balance': a.balanceCents}
print(json.dumps(out))
'''
r = subprocess.run([sys.executable, '-B', '-c', CODE], cwd=sys.argv[1], capture_output=True, text=True, timeout=30)
print(r.stdout.strip() or json.dumps({'result': 'crash', 'err': r.stderr[-300:]}))
