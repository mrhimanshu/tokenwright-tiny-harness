"""Hard tier: same scenarios, but (1) the fact B needs is stated indirectly in A's memory, among more notes,
(2) the user's request is vaguer, and (3) B's memory holds a STALE belief about A (what B would assume if not told)."""
import copy, random
from scenarios import BY_ID

NOISE = [
    "- Weekly sync: Mondays 10:00 UK. Notes in the shared doc.",
    "- Code review: two approvals for anything touching production.",
    "- Logging: structured JSON, 30-day retention.",
    "- 11 Dec: renamed the main branch to trunk.",
    "- Staging resets every night at 02:00 UTC.",
    "- Linting: ESLint + Prettier, enforced in CI.",
    "- 4 Dec: upgraded CI runners; builds are 40% faster.",
    "- Holiday cover: one person on call 24 Dec - 2 Jan.",
    "- Open question: move error alerts from email to Slack?",
    "- Secrets live in the vault; never in the repo.",
    "- 9 Dec retro: too many late-Friday deploys. Rule: no deploys after 15:00 on Fridays.",
    "- Accessibility audit planned for February.",
    "- Docs for this project live in /docs/internal.",
    "- 16 Dec: tidied old feature flags (14 removed).",
]

H = {
    "payments": dict(
        a_core=["- 20 Dec 2026: checkout now sends an Idempotency-Key header on every payment request (part of the API migration).",
                "- All our backend calls are served from the Dublin data centre; we have no US customers yet.",
                "- Payment client settings (to be reviewed): timeout 15 s, 2 retries. QA found duplicate charges on slow networks in early December."],
        b_extra="- eu-west = Dublin data centre; us-east = Virginia data centre.",
        task="QA keeps seeing payment timeouts at checkout. Put the right timeout and retry numbers in our payment client config. "
             "Finish with one line of JSON: {\"timeout_s\": number, \"max_retries\": number}.",
        dep=[r"\bv2\b|version 2|idempotency", r"\bEU\b|eu-west|europe|ireland|dublin"]),
    "newsletter": dict(
        a_core=["- UK storefront went live 3 Dec 2026.",
                "- France: postponed to spring 2027, no date yet.",
                "- The .de storefront goes live on 14 Jan 2027 (German copy, local payment methods); its announcement goes out via the newsletter."],
        b_extra="- Website launch team's next market, per their November plan: France on 4 Feb 2027 (announce to the FR list, 6,300 subscribers, sends Mondays).",
        task="When does the announcement for our next launch go out, and to how many people? "
             "Finish with one line of JSON: {\"send_date\": \"YYYY-MM-DD\", \"recipients\": number}.",
        dep=[r"german|germany|\bDE\b|\.de\b", r"14 jan|jan(uary)? 14|2027-01-14|14\.01|14/01"]),
    "docs": dict(
        a_core=["- 22 Dec 2026: POST /v2/payments is live. The single-charge endpoint POST /v1/charge goes away on 31 Mar 2027.",
                "- /v1/charges-batch and /v1/refund keep working until a later release."],
        b_extra="- Payments API roadmap we were told in November: /v1/refund is the next endpoint to be retired.",
        task="Find every public docs page that will break when we remove the old endpoint. "
             "Finish with one line of JSON: {\"pages\": [\"docs/....md\", ...]}.",
        dep=[r"/v1/charge(?![s-])"]),
    "metrics": dict(
        a_core=["- Q4 2026 board meeting: 12 January 2027. Slides due 8 Jan. Slide 4: active customers, Q4.",
                "- 2 Dec, from the CFO: every number in board materials has to match what Finance reports to investors (billing-based), not product dashboards."],
        b_extra="- In Q3 the board deck team used the product definition (logged in last 30 days).",
        task="What's our active customer count for the Q4 slide? "
             "Finish with one line of JSON: {\"active_customers_q4\": number}.",
        dep=[r"financ|invoice|billing|CFO|investor"]),
    "crash": dict(
        a_core=["- 26 Dec 2026: crash reports attached to failed sync calls, Android app build 4.12.1, 1,940 events since 24 Dec. Top of the trace:\n"
                "  java.lang.NullPointerException\n    at java.util.HashMap.get(HashMap.java:556)\n    at com.shop.session.SessionStore.restore(SessionStore.kt:88)\n    at com.shop.sync.SyncWorker.doWork(SyncWorker.kt:41)",
                "- The sync API itself is healthy (p99 210 ms)."],
        b_extra="",
        task="The mobile app is crashing behind those sync errors. Is it a known crash, and when will it be fixed? "
             "Finish with one line of JSON: {\"introduced_in\": \"x.y.z\", \"fixed_in\": \"x.y.z\"}.",
        dep=[r"SessionStore"]),
    "venue": dict(
        a_core=["- Talk: \"Shipping agents safely\", 25 minutes, Room B.",
                "- 18 Dec: organisers moved my slot to the second day of the conference, 14:00 (same room).",
                "- Laptop: MacBook with HDMI. The live demo needs a wired internet connection (Wi-Fi dropped during last year's demo)."],
        b_extra="- Draft schedule (November): \"Shipping agents safely\" is Day 1, 11:00, Room B.",
        task="Will my demo setup work in my room? Is there HDMI and wired internet? "
             "Finish with one line of JSON: {\"hdmi\": true/false, \"wired_internet\": true/false}.",
        dep=[r"day 2|21 jan|jan(uary)? 21|second day|day two", r"room b"]),
    "refund": dict(
        a_core=["- Open ticket #8812 from Ana Lopes (ana@lopes-studio.pt) asking for her money back. Team plan, billed yearly, customer since spring 2024; her renewal payment went through 6 days ago."],
        b_extra="",
        task="Can she still get her money back? How many days does she have from her payment date? "
             "Finish with one line of JSON: {\"refund_days\": number}.",
        dep=[r"annual|yearly", r"legacy|2024|before 2025|spring|march"]),
    "maint": dict(
        a_core=["- The big fine-tuning run starts 2 Jan 2027 and runs about 3 weeks on GPU pool gpu-a. Checkpoints every 2 hours.",
                "- 15 Dec: our quota moved from the Dublin pool to the Virginia pool (same gpu-a type)."],
        b_extra="- eu-west = Dublin, us-east = Virginia. ML training's quota (Oct request): gpu-a in eu-west.",
        task="Will anything interrupt my big run? If so, when does it start and for how long? "
             "Finish with one line of JSON: {\"start_utc\": \"YYYY-MM-DD HH:MM\", \"hours\": number}.",
        dep=[r"gpu-a", r"us-east|us east|virginia"]),
}

def hard(sid):
    s = copy.deepcopy(BY_ID[sid]); h = H[sid]; rnd = random.Random(sid)
    lines = s["a_mem"].strip().split("\n")
    head, keep = lines[0], [l for l in lines[1:] if l.startswith("- Stays inside")]
    body = rnd.sample(NOISE, 9) + h["a_core"]; rnd.shuffle(body)
    s["a_mem"] = "\n".join([head] + body[:6] + keep + body[6:]) + "\n"
    if h["b_extra"]:
        bl = s["b_mem"].rstrip().split("\n"); bl.insert(len(bl) - 1, h["b_extra"]); s["b_mem"] = "\n".join(bl) + "\n"
    s["task"], s["dep"] = h["task"], h["dep"]
    return s
