"""EP066 analysis: accuracy by model x condition x task, plus sampling explanations (flash visible? spin aliased?)."""
import json, sys, math, collections
sys.path.insert(0, '.')
from clips import spec, sample_times
_seen=set(); R=[]
for l in open('results.jsonl'):
    x=json.loads(l); k=(x['model'],x['cond'],x['task'],x['v'],x['rep'])
    if k not in _seen: _seen.add(k); R.append(x)
CONDS = ['f1', 'f4', 'f8', 'f16', 'f32', 'f64', 'grid16', 'grid64', 'grid64L']
TASKS = ['bounce', 'spin', 'flash', 'order', 'race']
def n_of(c): return 16 if c == 'grid16' else 64 if c.startswith('grid64') else int(c[1:])

def flash_visible(v, c):
    s = spec('flash', v)
    if s['t'] is None: return None
    return any(s['t'] <= t < s['t'] + s['dur'] for t in sample_times(n_of(c)))

def spin_apparent(v, c):
    s = spec('spin', v); n = n_of(c)
    if n == 1: return None
    step = (s['d'] * 360 * s['rate'] * 10 / n) % 360
    return 'clockwise' if step < 180 else 'counterclockwise'

out = {}
for m in sorted({r['model'] for r in R}):
    print('\n==', m)
    rows = [r for r in R if r['model'] == m]
    print('cond    ' + ''.join(f'{t:>9}' for t in TASKS) + '      ALL   in_tok  out_tok   $/call')
    for c in CONDS:
        rc = [r for r in rows if r['cond'] == c]
        if not rc: continue
        line = f'{c:7} '
        for t in TASKS:
            x = [r for r in rc if r['task'] == t]
            line += f'{sum(r["correct"] for r in x):>4}/{len(x):<4}'
        acc = sum(r['correct'] for r in rc) / len(rc)
        it = sum(r['usage']['input_tokens'] for r in rc) / len(rc); ot = sum(r['usage']['output_tokens'] for r in rc) / len(rc)
        cc = sum(r['cost'] for r in rc) / len(rc)
        line += f'  {100*acc:5.1f}%  {it:7.0f}  {ot:7.0f}  {cc:.5f}'
        print(line)
        out.setdefault(m, {})[c] = dict(acc=round(acc, 4), n=len(rc), in_tok=round(it), out_tok=round(ot), cost=round(cc, 6),
            **{t: [sum(r['correct'] for r in rc if r['task'] == t), sum(1 for r in rc if r['task'] == t)] for t in TASKS})
    # flash breakdown
    print('flash: cond, flash-in-a-frame -> correct/n, not-in-frame -> said none/n, empty clips -> none/n (false alarms)')
    for c in CONDS:
        fx = [r for r in rows if r['cond'] == c and r['task'] == 'flash']
        if not fx: continue
        vis = [r for r in fx if flash_visible(r['v'], c) is True]; inv = [r for r in fx if flash_visible(r['v'], c) is False]; emp = [r for r in fx if r['gold'] == 'none']
        print(f'  {c:7} visible {sum(r["correct"] for r in vis)}/{len(vis)}   not sampled: said none {sum(r["answer"].startswith("none") for r in inv)}/{len(inv)}   empty: none {sum(r["correct"] for r in emp)}/{len(emp)}')
    print('spin: cond, true direction correct / followed the APPARENT (aliased) direction / clips where aliasing flips direction')
    for c in CONDS:
        sx = [r for r in rows if r['cond'] == c and r['task'] == 'spin']
        if not sx or c == 'f1': continue
        al = [r for r in sx if spin_apparent(r['v'], c) != r['gold']]
        fol = sum(1 for r in sx if spin_apparent(r['v'], c) in r['answer'].replace('-', '').replace(' ', '') and (spin_apparent(r['v'], c) == 'counterclockwise' or 'counter' not in r['answer'].replace('-', '') and 'anti' not in r['answer']))
        print(f'  {c:7} correct {sum(r["correct"] for r in sx)}/{len(sx)}  followed apparent {fol}/{len(sx)}  aliased clips {len(al)}/{len(sx)} -> correct on those {sum(r["correct"] for r in al)}')
    bx = [r for r in rows if r['task'] == 'bounce']
    print('bounce: mean |error| by cond', {c: round(sum(abs(int((__import__("re").search(r"\d+", r["answer"]) or [0])[0]) - r['gold']) for r in bx if r['cond'] == c) / max(1, sum(1 for r in bx if r['cond'] == c)), 2) for c in CONDS})
print('\nTOTAL cost $%.3f, runs %d' % (sum(r['cost'] for r in R), len(R)))
json.dump(out, open('summary.json', 'w'), indent=1)
