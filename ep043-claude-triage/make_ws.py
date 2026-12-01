"""Build a clean triage workspace (no answer key, no README) with the sample's files and a SARIF of chosen ids."""
import json, sys, shutil, os
ws, ids = sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 else None
SRC = '/tmp/tw43data/BenchmarkPython'
sample = [json.loads(l) for l in open('data/sample.jsonl')]
if ids: sample = [p for p in sample if p['fid'] in ids]
os.makedirs(ws + '/testcode', exist_ok=True)
shutil.copytree(SRC + '/helpers', ws + '/helpers', dirs_exist_ok=True)
shutil.copy(SRC + '/app.py', ws + '/app.py')
shutil.copy(SRC + '/requirements.txt', ws + '/requirements.txt')
for p in sample: shutil.copy(SRC + '/' + p['uri'], ws + '/' + p['uri'])
s = json.load(open('data/bandit_full.sarif'))
s['runs'][0]['results'] = [p['result'] for p in sample]
json.dump(s, open(ws + '/bandit.sarif', 'w'), indent=1)
print(len(sample), 'findings ->', ws)
