"""EP043 lab, cheap arm: ONE Claude call per scanner finding (no agents), same 60 Bandit findings as the plugin.
The model sees the finding (rule, message, file:line), the flagged file and the small helpers/ module. No answer key.
usage: run_api.py --arms haiku,sonnet --reps 3
"""
import argparse, json, os, random, re, threading, time, glob
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import anthropic
HERE = Path(__file__).parent
SRC = '/tmp/tw43data/BenchmarkPython'
KEY = open(os.path.expanduser('~/.config/anthropic/key')).read().strip()
client = anthropic.Anthropic(api_key=KEY, max_retries=8, timeout=300)
PRICE = {'claude-haiku-5-5': (0.10, 0.50), 'claude-sonnet-5-5': (2.0, 10.0), 'claude-opus-5-5': (4.0, 20.0)}
ARMS = {'haiku': 'claude-haiku-5-5', 'sonnet': 'claude-sonnet-5-5', 'opus': 'claude-opus-5-5'}
LOCK = threading.Lock()
HELPERS = ''.join(f'\n--- {Path(p).relative_to(SRC)} ---\n' + open(p).read() for p in sorted(glob.glob(SRC + '/helpers/*.py')))
SYSTEM = ('You triage findings from a static security scanner (Bandit) for a Python Flask app. For the finding, decide '
          'from the code whether it is a real, exploitable vulnerability (attacker-controlled data reaches the flagged '
          'operation, or the weakness is really present in a reachable route) or a false positive. '
          'End your reply with one line exactly: VERDICT: TRUE_POSITIVE or VERDICT: FALSE_POSITIVE')

def prompt(p):
    r = p['result']
    code = open(f"{SRC}/{p['uri']}").read()
    return (f"Finding: Bandit {r['ruleId']} at {p['uri']}:{p['line']}\nMessage: {r['message']['text']}\n"
            f"Severity {r['properties']['issue_severity']}, confidence {r['properties']['issue_confidence']}\n\n"
            f"--- {p['uri']} ---\n{code}\n\nHelper modules the app imports:{HELPERS}")

def call(arm, p, rep):
    model = ARMS[arm]
    t0 = time.time()
    try:
        r = client.messages.create(model=model, max_tokens=8000, system=SYSTEM,
                                   messages=[{'role': 'user', 'content': prompt(p)}])
    except anthropic.APIError as e:
        return {'arm': arm, 'fid': p['fid'], 'rep': rep, 'error': str(e)[:300]}
    text = ''.join(b.text for b in r.content if b.type == 'text')
    m = re.findall(r'VERDICT:\s*\**\s*(TRUE_POSITIVE|FALSE_POSITIVE)', text)
    verdict = m[-1] if m else None
    pin, pout = PRICE[model]; u = r.usage
    return {'arm': arm, 'model': model, 'fid': p['fid'], 'test': p['test'], 'cat': p['cat'], 'real': p['real'],
            'rep': rep, 'verdict': verdict, 'keep': verdict == 'TRUE_POSITIVE', 'ok': (verdict == 'TRUE_POSITIVE') == p['real'] if verdict else None,
            'stop': r.stop_reason, 'in': u.input_tokens, 'out': u.output_tokens, 'sec': round(time.time() - t0, 2),
            'cost': (u.input_tokens * pin + u.output_tokens * pout) / 1e6, 'tail': text[-300:], 'ts': time.time()}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--arms', required=True); ap.add_argument('--reps', type=int, default=3)
    ap.add_argument('--n', type=int, default=60); ap.add_argument('--out', default='results.jsonl'); ap.add_argument('--workers', type=int, default=6)
    a = ap.parse_args()
    items = [json.loads(l) for l in open(HERE / 'data/sample.jsonl')][:a.n]
    out = HERE / a.out; done = set()
    if out.exists():
        for l in open(out):
            r = json.loads(l)
            if 'error' not in r: done.add((r['arm'], r['fid'], r['rep']))
    jobs = [(arm, p, rep) for rep in range(a.reps) for arm in a.arms.split(',') for p in items if (arm, p['fid'], rep) not in done]
    random.Random(7).shuffle(jobs); print(len(jobs), 'calls', flush=True)
    cost = [0.0]; n = [0]
    def work(j):
        r = call(*j)
        with LOCK:
            with open(out, 'a') as f: f.write(json.dumps(r) + '\n')
            cost[0] += r.get('cost', 0); n[0] += 1
            if n[0] % 30 == 0 or 'error' in r: print(n[0], f'${cost[0]:.3f}', r.get('error', ''), flush=True)
    with ThreadPoolExecutor(a.workers) as ex: list(ex.map(work, jobs))
    print('done', n[0], f'${cost[0]:.3f}')
if __name__ == '__main__': main()
