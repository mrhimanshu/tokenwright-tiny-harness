import importlib, os, sys, traceback

# runs every test* function in tests/test_*.py. usage: python3 run_tests.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
passed, failed = 0, 0
for fileName in sorted(os.listdir('tests')):
  if not (fileName.startswith('test_') and fileName.endswith('.py')):
    continue
  module = importlib.import_module('tests.' + fileName[:-3])
  for name in sorted(dir(module)):
    if not name.startswith('test'):
      continue
    try:
      getattr(module, name)()
      passed += 1
      print('PASS', fileName, name)
    except Exception:
      failed += 1
      print('FAIL', fileName, name)
      traceback.print_exc(limit=2)
print(passed, 'passed,', failed, 'failed')
sys.exit(1 if failed else 0)
