import json, collections, statistics as st
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent / "runs"
S = [json.loads(l) for l in open(R / "students.jsonl")]
E = np.load(R / "emb_minilm.npz")
out = {"teachers": {}, "students": {}, "curve": {}}
for t in ("haiku", "opus"):
    accs = [json.load(open(R / f"{t}_test_r{r}.summary.json"))["agree_with_human"] for r in range(3)]
    costs = [json.load(open(R / f"{t}_test_r{r}.summary.json"))["cost_list_usd"] for r in range(3)]
    tr = json.load(open(R / f"{t}_train.summary.json"))
    out["teachers"][t] = {"test_acc_runs": accs, "test_acc_mean": st.mean(accs), "test_cost_list_per_3080": st.mean(costs),
                          "train_label_agree_human": tr["agree_with_human"], "train_label_cost_list": tr["cost_list_usd"],
                          "train_label_cost_batch": tr["cost_batch_usd"]}
for s in S:
    key = f'{s["student"]}_{s["labels"]}'
    if s["n"] >= 10000:
        out["students"][key] = s
    out["curve"].setdefault(key, {}).setdefault(s["n"] if s["n"] < 10000 else "all", []).append(s["acc"])
out["minilm_encode_test_s"] = float(E["enc_test_s"]); out["minilm_encode_train_s"] = float(E["enc_train_s"])
# test items: run consistency and examples
tt = {t: [[json.loads(l) for l in open(R / f"{t}_test_r{r}.jsonl")] for r in range(3)] for t in ("haiku", "opus")}
P = json.load(open(R / "student_preds_full.json"))
n = len(tt["opus"][0])
op = [[tt["opus"][r][i]["claude"] for r in range(3)] for i in range(n)]
human = [tt["opus"][0][i]["human"] for i in range(n)]
text = [tt["opus"][0][i]["text"] for i in range(n)]
wrong_all3 = [i for i in range(n) if all(x != human[i] for x in op[i])]
same_wrong_all3 = [i for i in wrong_all3 if len(set(op[i])) == 1]
out["opus_wrong_all3"] = len(wrong_all3); out["opus_same_wrong_all3"] = len(same_wrong_all3)
out["opus_runs_identical_items"] = sum(len(set(o)) == 1 for o in op)
pairs = collections.Counter((human[i], op[i][0]) for i in same_wrong_all3)
out["top_confusions_opus"] = pairs.most_common(12)
stud = P["minilm_opus"]
ex = [i for i in same_wrong_all3 if stud[i] == op[i][0]]
out["opus_student_copies_consistent_mistake"] = [len(ex), len(same_wrong_all3)]
out["examples"] = [{"text": text[i], "human": human[i], "opus": op[i][0], "student_opus": stud[i], "student_human": P["minilm_human"][i]} for i in ex[:40]]
(R / "analysis.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k not in ("examples", "students")}, indent=1)[:4000])
for k, v in out["students"].items(): print(k, round(v["acc"], 4), "copies_opus", round(v["copies_opus_mistakes"], 3), "copies_haiku", round(v["copies_haiku_mistakes"], 3))
for e in out["examples"][:40]: print(e)
