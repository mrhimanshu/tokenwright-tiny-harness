"""Build the skill library + task set with Claude Sonnet 5.6.
library.json: 120 domains x 5 related skills (name, description) = 600 skills.
tasks.json: one request per 'core' skill (1 random skill in each of 60 domains) + 15 requests no skill covers."""
import json, os, random, re, concurrent.futures as cf
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
C = anthropic.Anthropic(max_retries=8)
HERE = os.path.dirname(os.path.abspath(__file__))
M = "claude-sonnet-5-6"

def ask(prompt, max_tokens=16000):
    r = C.messages.create(model=M, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}], output_config={"effort": "low"})
    t = "".join(getattr(b, "text", "") for b in r.content)
    m = re.search(r"```(?:json)?\s*\n(.*?)```", t, re.S)
    return json.loads(m.group(1) if m else t), r.usage

def domains():
    d, _ = ask("List 130 distinct areas of work that developers and knowledge workers install AI-agent skills for "
               "(e.g. 'PDF files', 'Git history', 'Terraform', 'Slack messages', 'unit testing in Python', 'invoices', 'SQL migrations', 'image resizing', 'release notes'). "
               "Mix software engineering, data, documents, office, design, ops, writing, finance, marketing. Short names, no overlaps. "
               "Reply with a JSON list of strings in a ```json block only.")
    return list(dict.fromkeys(d))[:120]

def skills_for(chunk):
    p = ("You are writing a realistic library of AI-agent skills (like Claude Code SKILL.md files). For EACH area below, write exactly 5 skills "
         "that a real team might install: related but clearly different jobs inside that area (e.g. for 'PDF files': fill a PDF form, merge/split PDFs, "
         "extract tables from a PDF, redact a PDF, OCR a scanned PDF). Each skill: a unique kebab-case name (2-4 words) and a one-sentence description "
         "of 18-35 words in the style 'Does X. Use when the user asks to Y.' Descriptions must make the difference between sibling skills clear.\n"
         "Areas:\n" + "\n".join(f"- {a}" for a in chunk) +
         '\nReply with a ```json block only: {"<area>": [{"name": ..., "description": ...}, x5], ...}')
    d, _ = ask(p)
    return d

def tasks_for(items):
    p = ("For each AI-agent skill below, write ONE realistic request a user would type to an assistant that has this skill installed, "
         "where this skill (and none of its sibling skills, listed) is the right one to use. 1-3 sentences, concrete details (file names, numbers), "
         "natural wording, do NOT copy the skill's name or its key phrases word for word.\n\n" +
         "\n".join(f"{i}. SKILL {it['name']}: {it['description']}\n   siblings: " + "; ".join(s['name'] for s in it['siblings']) for i, it in enumerate(items)) +
         '\nReply with a ```json block only: [{"skill": <name>, "request": <text>}, ...] in the same order.')
    d, _ = ask(p)
    return d

if __name__ == "__main__":
    random.seed(100)
    doms = domains(); print(len(doms), "domains")
    chunks = [doms[i:i + 10] for i in range(0, len(doms), 10)]
    lib = {}
    with cf.ThreadPoolExecutor(6) as ex:
        for d in ex.map(skills_for, chunks): lib.update(d)
    seen = set(); library = []
    for area in doms:
        for s in lib.get(area, [])[:5]:
            if s["name"] in seen: continue
            seen.add(s["name"]); library.append(dict(area=area, name=s["name"], description=s["description"]))
    print(len(library), "skills")
    json.dump(library, open(os.path.join(HERE, "library.json"), "w"), indent=1)
    by_area = {}
    for s in library: by_area.setdefault(s["area"], []).append(s)
    full = [a for a in doms if len(by_area.get(a, [])) == 5]
    core_areas = random.sample(full, 60)
    items = []
    for a in core_areas:
        t = random.choice(by_area[a]); items.append(dict(t, siblings=[s for s in by_area[a] if s is not t]))
    out = []
    with cf.ThreadPoolExecutor(6) as ex:
        for d in ex.map(tasks_for, [items[i:i + 10] for i in range(0, 60, 10)]): out += d
    tasks = []
    for it, o in zip(items, out):
        assert o["skill"] == it["name"], (o, it["name"])
        tasks.append(dict(id=f"t{len(tasks)+1:02d}", kind="skill", target=it["name"], area=it["area"], request=o["request"]))
    none, _ = ask("Write 15 short, varied requests a user might type to a general AI assistant that need NO special tool or skill: quick facts, "
                  "a definition, simple arithmetic, a one-line opinion, a tiny code explanation pasted inline. 1-2 sentences each. "
                  "Reply with a ```json list of strings only.")
    for q in none[:15]: tasks.append(dict(id=f"n{len(tasks)-59:02d}", kind="none", target=None, area=None, request=q))
    json.dump(dict(core=[t["target"] for t in tasks if t["kind"] == "skill"], tasks=tasks), open(os.path.join(HERE, "tasks.json"), "w"), indent=1)
    print(len(tasks), "tasks")
