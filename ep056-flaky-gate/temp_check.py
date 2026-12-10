import os, anthropic, json
c = anthropic.Anthropic(api_key=open(os.path.expanduser("~/.config/anthropic/key")).read().strip())
out = {}
for m in ("claude-haiku-5-5", "claude-sonnet-5-5"):
    try:
        r = c.messages.create(model=m, max_tokens=50, extra_body={"temperature": 0}, messages=[{"role": "user", "content": "Say hi"}])
        out[m] = "accepted"
    except anthropic.BadRequestError as e:
        out[m] = "400: " + str(e)[:300]
print(json.dumps(out, indent=1))
json.dump(out, open("temp_check.json", "w"), indent=1)
