"""Pixel match + summary per model x arm. Reads scores.jsonl, writes pixels.jsonl + summary.json."""
import json, re, statistics as st, numpy as np
from PIL import Image
from collections import defaultdict
EXPECT = {
 "pricing": ["Team","Most popular","$24","per seat / month","Everything your team needs","Unlimited projects","Shared design tokens","Review links with comments","Priority support","Start free trial","14 days free. No card required."],
 "signin": ["Welcome back","Sign in to your Acme workspace","Work email","you@company.com","Password","Forgot?","Keep me signed in","Sign in","or","Continue with SSO","New to Acme?","Create an account"],
 "usage": ["Usage this week","Dec 1 – Dec 7 · all projects","Live","48,210","182 ms","0.42%","+12.4%","−8.1%","+0.05%","Monthly quota","68% of 250,000"],
}
BG = (0xF4, 0xF5, 0xF9)
def pix(ref, out):
    a = Image.open(ref).convert("RGB"); b = Image.open(out).convert("RGB")
    W = a.width; H = max(a.height, b.height)
    A = Image.new("RGB", (W, H), BG); A.paste(a, (0, 0)); B = Image.new("RGB", (W, H), BG); B.paste(b.crop((0, 0, W, b.height)), (0, 0))
    x = np.asarray(A).astype(int); y = np.asarray(B).astype(int)
    off = (np.abs(x - y).max(axis=2) > 24)
    return float(off.mean() * 100), H - a.height
rows = [json.loads(l) for l in open("scores.jsonl")]
out = []
for r in rows:
    p, dh = pix(f"inputs/{r['design']}/screenshot.png", r["shot"])
    import html as H
    src = H.unescape(re.sub(r"<[^>]+>", " ", open(f"outputs/{r['model']}/{r['design']}/{r['file']}").read()))
    src = re.sub(r"\s+", " ", src)
    raw = open(f"outputs/{r['model']}/{r['design']}/{r['file']}").read()
    t = (r["text"] + " " + src + " " + raw).upper()
    missing = [s for s in EXPECT[r["design"]] if s.upper() not in t]
    r2 = {k: r[k] for k in ["model","design","arm","rep","abs","hardcoded_colors","var_uses","px_literals","overflow360","overlaps360","docH","refH"]}
    r2.update(pixel_off_pct=round(p, 2), height_diff=r["docH"] - r["refH"], missing_text=missing)
    out.append(r2)
with open("pixels.jsonl", "w") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
g = defaultdict(list)
for r in out: g[(r["model"], r["arm"])].append(r)
summary = {}
for (m, a), rs in sorted(g.items()):
    s = dict(n=len(rs),
      pixel_off_median=round(st.median(r["pixel_off_pct"] for r in rs), 2),
      pixel_off_mean=round(st.mean(r["pixel_off_pct"] for r in rs), 2),
      pixel_off_by_design={d: round(st.median(r["pixel_off_pct"] for r in rs if r["design"] == d), 2) for d in EXPECT if any(r["design"] == d for r in rs)},
      hardcoded_colors_mean=round(st.mean(r["hardcoded_colors"] for r in rs), 1),
      runs_with_hardcoded=sum(r["hardcoded_colors"] > 0 for r in rs),
      var_uses_mean=round(st.mean(r["var_uses"] for r in rs), 1),
      abs_elements_mean=round(st.mean(r["abs"] for r in rs), 1),
      runs_with_abs=sum(r["abs"] > 0 for r in rs),
      overflow360=sum(r["overflow360"] for r in rs), overlap360=sum(r["overlaps360"] > 0 for r in rs),
      missing_text_runs=sum(bool(r["missing_text"]) for r in rs))
    summary[f"{m}|{a}"] = s
json.dump(summary, open("summary.json", "w"), indent=1, ensure_ascii=False)
for k, v in summary.items(): print(k, v)
