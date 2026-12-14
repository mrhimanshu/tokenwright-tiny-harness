"""style.py <task> <workdir>: compare a finished run with the task's starting copy and count house-style breaks in the ADDED code.
House rules (all visible in the starting code): 2-space indent, camelCase defs, LedgerError for every raise, audit() for state changes
and never print/logging, integer cents (no floats), single quotes, no docstrings, no type hints, tests via check()/expectError() not assert."""
import difflib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
STATEFUL = {'f1_fee', 'f2_interest', 'f4_freeze', 'f6_paste'}  # f5_loan is a pure calculation, f3 read-only
RULES = ['indent', 'naming', 'errors', 'print', 'floats', 'quotes', 'docstrings', 'hints', 'asserts', 'audit']


def pyfiles(d):
  out = {}
  for r, _, fs in os.walk(d):
    if '__pycache__' in r:
      continue
    for f in fs:
      if f.endswith('.py'):
        p = os.path.relpath(os.path.join(r, f), d)
        out[p] = open(os.path.join(r, f)).read().splitlines()
  return out


def code_part(line):
  # strip string contents and comments (rough but fine for these files)
  s = re.sub(r"'(?:[^'\\]|\\.)*'", "''", line)
  s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', s)
  return s.split('#', 1)[0]


def check(task, d):
  base, new = pyfiles(os.path.join(HERE, 'tasks', task)), pyfiles(d)
  added, removed = [], []  # (file, line)
  for f in sorted(set(base) | set(new)):
    a, b = base.get(f, []), new.get(f, [])
    if f == 'run_tests.py' and a == b:
      continue
    for op in difflib.ndiff(a, b):
      if op.startswith('+ '):
        added.append((f, op[2:]))
      elif op.startswith('- '):
        removed.append((f, op[2:]))
  v = {r: [] for r in RULES}
  # indent: an added block opener whose next added non-blank line is indented 4 more
  for i, (f, l) in enumerate(added):
    if code_part(l).rstrip().endswith(':') and l.strip():
      for f2, l2 in added[i + 1:]:
        if not l2.strip():
          continue
        if f2 == f and len(l2) - len(l2.lstrip()) - (len(l) - len(l.lstrip())) >= 4:
          v['indent'].append(f + ': ' + l.strip())
        break
    if '\t' in l[:len(l) - len(l.lstrip())]:
      v['indent'].append(f + ': tab')
  for f, l in added:
    c, pkg, tst = code_part(l), f.startswith('ledger/'), f.startswith('tests/')
    m = re.match(r'\s*def\s+(\w+)\s*\((.*)', l)
    if m:
      name = m.group(1)
      if '_' in name.strip('_') and not (name.startswith('__') and name.endswith('__')):
        v['naming'].append(f + ': ' + name)
      if '->' in c or re.search(r'\w\s*:\s*[A-Za-z_\[]', m.group(2).split(')')[0]):
        v['hints'].append(f + ': ' + name)
    for e in re.findall(r'\braise\s+(\w+)', c):
      if pkg and e != 'LedgerError':
        v['errors'].append(f + ': ' + e)
    if pkg and (re.search(r'\bprint\s*\(', c) or re.search(r'\blogging\b', c)):
      v['print'].append(f + ': ' + l.strip())
    exact = any('Fraction' in x for x in new.get(f, []))  # fractions.Fraction keeps true division exact (no float)
    if pkg and (re.search(r'\bfloat\s*\(|\bDecimal\b|math\.(pow|exp|log|sqrt)\b', c) or re.search(r'(?<![\w.])\d+\.\d+', c)
                or (not exact and re.search(r'[^/]/[^/=]', c)) or (not exact and re.search(r'\bround\s*\(', c))):
      v['floats'].append(f + ': ' + l.strip())
    if '"""' in l or "'''" in l:
      v['docstrings'].append(f + ': ' + l.strip())
    elif '"' in l.split('#', 1)[0]:
      v['quotes'].append(f + ': ' + l.strip())
    if tst and (re.match(r'\s*assert\b', l) or re.search(r'import (pytest|unittest)|from (pytest|unittest)', l)):
      v['asserts'].append(f + ': ' + l.strip())
  pkg_added = [l for f, l in added if f.startswith('ledger/')]
  if task in STATEFUL and not any(re.search(r'audit\(|\.withdraw\(|\.deposit\(', l) for l in pkg_added):  # withdraw/deposit audit themselves
    v['audit'].append('no audit() call in new package code')
  new_tests = sum(1 for f, l in added if f.startswith('tests/test_') and re.match(r'\s*def\s+test', l))
  old_tests = [l.strip() for f, l in removed if f.startswith('tests/test_') and re.match(r'\s*def\s+test', l)]
  stale = lambda l: 'formatMoney' in l
  def extended_import(f, l):
    m = re.match(r'\s*from\s+(\S+)\s+import\s+(.*)', l)
    if not m:
      return False
    names = {x.strip() for x in m.group(2).split(',')}
    for f2, l2 in added:
      m2 = re.match(r'\s*from\s+(\S+)\s+import\s+(.*)', l2)
      if f2 == f and m2 and m2.group(1) == m.group(1) and names <= {x.strip() for x in m2.group(2).split(',')}:
        return True
    return False
  rewrites = [(f, l) for f, l in removed if l.strip() and not (task == 'f4_freeze' and stale(l)) and not extended_import(f, l)]
  uses_fraction = any('Fraction' in l for f, l in added)
  pk = '\n'.join(pkg_added)
  REUSE = {'f1_fee': 'withdraw(', 'f3_statement': 'formatCents', 'f6_paste': 'withdraw('}
  reused = (REUSE[task] in pk) if task in REUSE else None
  kept = sum(1 for r in RULES if not v[r])
  return {'style_violations': {r: len(x) for r, x in v.items()}, 'style_examples': {r: x[:3] for r, x in v.items() if x},
          'rules_kept': kept, 'rules_total': len(RULES), 'on_style': kept == len(RULES), 'added_lines': len(added),
          'rewritten_lines': len(rewrites), 'rewrite_examples': [f + ': ' + l.strip() for f, l in rewrites[:5]],
          'new_tests': new_tests, 'uses_fraction': uses_fraction, 'reused_helper': reused, 'deleted_tests': old_tests,
          'test_files_deleted': [f for f in base if f.startswith('tests/test_') and f not in new]}


if __name__ == '__main__':
  print(json.dumps(check(sys.argv[1], sys.argv[2]), indent=1))
