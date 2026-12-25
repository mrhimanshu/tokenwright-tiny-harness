"""Six feature requests, written the way people actually type them (one chatty paragraph, details buried).
Each states its requirements clearly somewhere in the text, plus an exact interface so hidden tests can call it.
check.py has one hidden test per requirement (ids R1..Rn)."""

TASKS = {}

TASKS["invoice"] = dict(
    title="Checkout totals",
    request="""hey, can you write the checkout total function for the shop? everything is in integer pence, never floats. \
an order is a list of lines like {"sku": "A1", "qty": 3, "unit_pence": 250}. lines with qty of zero or less are just ignored, \
and if the same sku shows up on more than one line treat it as one line (add the quantities) before doing anything else. \
if someone buys 10 or more units of one sku they get 5% off that sku's line (round the discount down to a whole penny). \
coupons: "SAVE10" is 10% off the goods after the bulk discount, rounded down, but never more than 2000 pence off. "FREESHIP" means no shipping. \
people type coupons badly so ignore case and spaces around it; anything else that isn't empty/None should raise ValueError("unknown coupon"). \
shipping is 499 pence when the goods after discounts come to under 5000, otherwise free, and an empty order (nothing left after ignoring lines) costs nothing at all, no shipping. \
VAT is 20% for country "GB" and 0 for any other country, charged on goods after discounts plus shipping, rounded half up to the penny. \
return a dict with subtotal (goods before any discount), discount (bulk + coupon together), shipping, vat and total.""",
    interface="def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict",
)

TASKS["ratelimit"] = dict(
    title="Per-user rate limiter",
    request="""need a small rate limiter class for the API. RateLimiter(limit, window) where window is in seconds; allow(user, now) returns True or False, \
and now is a float timestamp we pass in (makes it testable). it's a sliding window: a request at time t counts against requests in the last window seconds, \
and a request exactly window seconds old has already expired. each user has their own budget. important: denied requests must NOT count against the user, \
only allowed ones do. user ids should be treated case-insensitively ("Bob" and "bob" are the same person). anyone whose id starts with "admin:" is never limited \
and their requests aren't tracked. also add remaining(user, now) that says how many more requests would be allowed right now (admins get -1 meaning unlimited), \
and reset(user) that wipes one user's history. if now ever goes backwards compared to the last call for that user, raise ValueError. limit=0 means block everyone \
(except admins), and a negative limit or a window that isn't positive should raise ValueError in the constructor.""",
    interface="class RateLimiter:\n    def __init__(self, limit: int, window: float): ...\n    def allow(self, user: str, now: float) -> bool: ...\n    def remaining(self, user: str, now: float) -> int: ...\n    def reset(self, user: str) -> None: ...",
)

TASKS["duration"] = dict(
    title="Duration parser",
    request="""write parse_duration(text) that turns what users type in the timer box into whole seconds. they type things like "1h30m", "90s", "2d", \
"1h 30m" with spaces, upper or lower case, and "1.5h" (decimals allowed, round the final answer to the nearest second, halves round up). units are w, d, h, m, s. \
they also type clock style: "1:30" is minutes:seconds and "1:02:03" is hours:minutes:seconds. a bare number with no unit, like "45", means minutes, not seconds. \
long words work too: "2 hours 5 minutes", "1 day", "3 mins", "10 secs", "1 week". anything empty, negative, or unparseable raises ValueError, \
and so does anything over 30 days in total. also write format_duration(seconds) for the reverse: largest units first, skip units that are zero, \
separated by spaces, like "1h 30m" or "2d 5s"; days are the biggest unit there (no weeks, so 8 days is "8d") and 0 is "0s".""",
    interface="def parse_duration(text: str) -> int\ndef format_duration(seconds: int) -> str",
)

TASKS["slug"] = dict(
    title="URL slugs",
    request="""we need slugify(title, existing) for blog post URLs. lowercase everything; accented letters become plain ones (é to e, ü to u), and german ß becomes "ss". \
"&" becomes the word "and". apostrophes just vanish without leaving a gap, so "Don't Panic" is "dont-panic". any other run of characters that isn't a letter or digit \
becomes a single hyphen, and there are never hyphens at the start or end. keep it to 50 characters max, but don't cut a word in half: cut at the last hyphen that fits \
(and if the very first word alone is longer than 50, just hard-cut at 50). if nothing is left, the slug is "untitled". existing is a collection of slugs already taken: \
if the slug is taken, add "-2", then "-3" and so on until it's free (the suffix doesn't count toward the 50 limit). digits stay as they are.""",
    interface="def slugify(title: str, existing=()) -> str",
)

TASKS["leaderboard"] = dict(
    title="Game leaderboard",
    request="""can you build the leaderboard function? input is a list of submissions (player, points, timestamp). player names are case-insensitive, \
so "Ann" and "ann" are the same player; show the spelling from their first submission (earliest timestamp). each player's score is their BEST single submission, \
not the sum. submissions with negative points are cheating, just drop them. a player only appears once they have at least 3 valid submissions. \
banned is a set of names (also case-insensitive) to leave out completely. sort by score high to low; when scores tie, whoever reached that score first \
(earliest timestamp of that best submission) goes first. ranks are the "1, 2, 2, 4" kind: equal scores share a rank and the next rank skips. \
return at most top entries (default 10) as dicts with rank, player and points.""",
    interface="def leaderboard(submissions: list[tuple[str, int, float]], banned=frozenset(), top: int = 10) -> list[dict]",
)

TASKS["splitbill"] = dict(
    title="Bill splitter",
    request="""write split_bill for the dinner app. total is in pence. the tip is tip_percent of the total, rounded half up to the penny, and gets added on. \
by default everyone pays the same, but weights (a dict name -> number) can say someone pays more, e.g. 2 means double share; anyone with weight 0 pays nothing. \
the shares must add up EXACTLY to total plus tip: give everyone the rounded-down amount first, then hand out leftover pennies one at a time to the people with \
the biggest weights first, and between equal weights in the order they appear in people. people names must be unique (ValueError otherwise), \
an empty people list, a negative total or a negative tip raise ValueError, and if every weight is zero raise ValueError too. return a dict name -> pence.""",
    interface="def split_bill(total: int, people: list[str], weights: dict | None = None, tip_percent: float = 0) -> dict",
)

ORDER = ["invoice", "ratelimit", "duration", "slug", "leaderboard", "splitbill"]

# ---------------- hard tier (added after the first six all passed) ----------------
TASKS["parking"] = dict(
    title="Car park fees",
    request="""ok so the car park pricing, sorry this is long, the ops team keep adding rules. write parking_fee(entry, exit, vehicle="car", blue_badge=False, validated=False, electric=False, lost_ticket=False) returning the fee in integer pence. \
entry and exit are naive datetimes. if exit is before entry raise ValueError. stays of 15 minutes or less are free (exactly 15:00 is free, 15 minutes and 1 second is not), and once you're past the grace period the whole stay is charged, grace included. \
we charge per started hour, so 61 minutes is 2 hours. the hourly rate is 250 pence, but if the car came IN on a saturday or sunday the rate is 150 for the whole stay (it's the entry day that decides). \
the stay is cut into 24-hour blocks counted from the entry time, and each block is capped at 1800 pence (a block with fewer hours is just hours times rate, capped). the last block can be partial, count its started hours. \
free hours come off before the rate: a blue badge gives the first 3 hours free, a shop validation gives the first 1 hour free, and they don't stack, blue badge wins if both. free hours only ever come off the first block. \
after the blocks are added up apply the vehicle: "car" pays as is, "motorbike" pays half, "van" pays one and a half times, both rounded UP to the penny, and any other vehicle type raises ValueError. \
then electric vehicles get 20% off, rounded down to a whole penny of discount. lost ticket overrides everything above: it's a flat 3000 pence whatever the vehicle, times, badge or electric (but exit before entry still raises).""",
    interface="def parking_fee(entry: datetime, exit: datetime, vehicle: str = 'car', blue_badge: bool = False, validated: bool = False, electric: bool = False, lost_ticket: bool = False) -> int",
)

TASKS["ledger"] = dict(
    title="Warehouse stock ledger",
    request="""need the stock ledger function for the warehouse. apply_events(events) takes a list of event dicts and returns the end state. every event has "type", "sku", "qty" and "ts" (a number), plus location fields depending on type. \
apply events in timestamp order, not list order; if two have the same ts keep their list order. sku codes are messy: compare them case-insensitively and ignore surrounding spaces, and use the UPPERCASE trimmed code in the output. \
qty must be a positive integer (bool doesn't count); anything else is an error: record the event's index in the ORIGINAL list in errors and skip it. same for an unknown type. \
types: "receive" adds qty at "loc". "ship" takes qty from "loc"; if there isn't enough, ship what's there and put the rest on backorder as {"sku", "qty"} (no backorder entry if nothing is short). \
backorders get filled automatically: whenever stock of that sku is received (anywhere), it goes to the oldest open backorders first (first in, first out), and only what's left over is added to the location; a filled backorder disappears, a partly filled one keeps its remaining qty. \
"return" adds qty to the special location "RETURNS" no matter what loc says, and returned stock never fills backorders. "adjust" sets the count of that sku at "loc" to exactly qty (here qty may also be 0, which is allowed only for adjust). \
"transfer" moves qty from "src" to "dst"; if src doesn't have enough, the whole transfer is an error (record the index, change nothing); a transfer never fills backorders either. stock can never go negative. \
return {"stock": {loc: {sku: qty}}, "backorders": [ {"sku", "qty"}, ... oldest first ], "errors": [sorted indexes]}, and leave out any sku with 0 stock and any location with nothing left.""",
    interface="def apply_events(events: list[dict]) -> dict",
)
ORDER += ["parking", "ledger"]
