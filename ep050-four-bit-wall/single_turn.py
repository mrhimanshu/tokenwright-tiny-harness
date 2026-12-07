"""EP050 single-turn test: first TW_N (20) GSM8K test questions, thinking off, one sample each (seed = idx), same sampling as the agent runs.
Usage: TW_MODEL=Q8_0 python single_turn.py"""
import json, os, re, time, requests
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://127.0.0.1:8090/v1/chat/completions"
M = os.environ["TW_MODEL"]
out = open(os.path.join(HERE, "single_turn.jsonl"), "a")
N = int(os.environ.get("TW_N", "20"))
for line in list(open(os.path.join(HERE, "gsm8k_first40.jsonl")))[:N]:
    q = json.loads(line)
    body = {"messages": [{"role": "user", "content": q["question"] + "\nSolve it step by step, briefly. End with a last line 'Answer: <number>'."}],
            "chat_template_kwargs": {"enable_thinking": False}, "max_tokens": 500, "seed": q["idx"]}
    t = time.time(); r = requests.post(URL, json=body, timeout=1800).json()
    txt = r["choices"][0]["message"]["content"] or ""
    m = re.findall(r"Answer:\s*\$?\s*(-?[\d,]*\.?\d+)", txt)
    got = m[-1].replace(",", "") if m else None
    ok = got is not None and abs(float(got) - float(q["answer"])) < 1e-6
    tm = r.get("timings", {})
    row = {"model": M, "idx": q["idx"], "answer": q["answer"], "got": got, "correct": ok, "secs": round(time.time() - t, 1),
           "predicted_n": tm.get("predicted_n"), "tg_s": tm.get("predicted_per_second"), "pp_s": tm.get("prompt_per_second"), "text": txt}
    out.write(json.dumps(row) + "\n"); out.flush()
    print(M, q["idx"], ok, got, q["answer"], row["secs"], flush=True)
