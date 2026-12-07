"""EP050: build the two test texts for the token-drift test.
chat.txt  = GSM8K test questions 0.. with their reference solutions (single-turn Q&A, math)
agent.txt = EP049 agent session transcripts (Qwen-family model, tiny harness v2): system prompt, task, tool calls (JSON), tool outputs (code, test runs).
Both rendered in Qwen3's ChatML layout. Cut to ~TOK tokens with llama-tokenize."""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOK = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
def ntok(s):
    p = subprocess.run([os.path.join(HERE, "bin", "llama-tokenize"), "-m", os.path.join(HERE, "models", "Qwen3-4B-Q4_K_M.gguf"), "--stdin", "--ids", "--log-disable"],
                       input=s, capture_output=True, text=True, env={**os.environ, "LD_LIBRARY_PATH": os.path.join(HERE, "bin")})
    return len(json.loads(p.stdout.strip().splitlines()[-1]))
def cm(role, txt): return f"<|im_start|>{role}\n{txt}<|im_end|>\n"
rows = [json.loads(l) for l in open(os.path.join(HERE, "gsm8k_first40.jsonl"))]
from urllib.request import urlopen
full = json.load(urlopen("https://datasets-server.huggingface.co/rows?dataset=openai/gsm8k&config=main&split=test&offset=0&length=40"))["rows"]
chat = ""
for r in full:
    sol = re.sub(r"<<[^>]*>>", "", r["row"]["answer"]).replace("####", "Answer:")
    nxt = chat + cm("user", r["row"]["question"]) + cm("assistant", sol)
    if ntok(nxt) > TOK: break
    chat = nxt
open(os.path.join(HERE, "kld", "chat.txt"), "w").write(chat)
EP49 = os.path.join(HERE, "..", "..", "EP049-bonsai-cpu", "lab", "runs")
agent = ""
for run in ["t3_page-nothink-2-1796603763239797231", "t4_cli-nothink-2-1796604440520354495", "t2_slug-nothink-1-1796595999371860988"]:
    msgs = json.load(open(os.path.join(EP49, run, "transcript.json")))
    for m in msgs:
        if m["role"] == "assistant":
            body = (m.get("content") or "")
            for c in m.get("tool_calls") or []:
                body += "\n<tool_call>\n" + json.dumps({"name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"] or "{}")}) + "\n</tool_call>"
            piece = cm("assistant", body.strip())
        elif m["role"] == "tool":
            piece = cm("user", "<tool_response>\n" + str(m["content"]) + "\n</tool_response>")
        else:
            piece = cm(m["role"], m["content"])
        if ntok(agent + piece) > TOK: break
        agent += piece
    else:
        continue
    break
open(os.path.join(HERE, "kld", "agent.txt"), "w").write(agent)
print("chat", ntok(chat), "agent", ntok(agent))
