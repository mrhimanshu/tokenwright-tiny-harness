"""Raw HTTP check (no SDK): does the API itself reject sampling params / prefill / forced tool_choice on the 5.5 models?"""
import os, json, requests
K = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
H = {"x-api-key": K, "anthropic-version": "2023-06-01", "content-type": "application/json"}
def call(model, **extra):
    body = dict(model=model, max_tokens=50, messages=[{"role": "user", "content": "Say hi."}]); body.update(extra)
    r = requests.post("https://api.anthropic.com/v1/messages", headers=H, json=body, timeout=60)
    return r.status_code, (r.json().get("error", {}).get("message", "") if r.status_code != 200 else "ok")[:160]
res = {}
for m in ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]:
    res[m] = {"temperature=1.0": call(m, temperature=1.0), "temperature=0": call(m, temperature=0), "top_p=0.9": call(m, top_p=0.9)}
res["claude-haiku-4-5"] = {"temperature=0": call("claude-haiku-4-5", temperature=0)}
res["claude-sonnet-4-5"] = {"plain": call("claude-sonnet-4-5")}
print(json.dumps(res, indent=1))
json.dump(res, open("rawcheck.json", "w"), indent=1)
# Same with the current API version header (what SDK 2.x sends by default)
H["anthropic-version"] = "2026-10-21"
res2 = {m: {"temperature=1.0": call(m, temperature=1.0), "plain": call(m)} for m in ["claude-haiku-5-5", "claude-sonnet-5-5"]}
print("api-version 2026-10-21:", json.dumps(res2))
json.dump({"2023-06-01": res, "2026-10-21": res2}, open("rawcheck.json", "w"), indent=1)
