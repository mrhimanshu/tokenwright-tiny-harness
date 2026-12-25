"""Vague tier: short requests that leave real decisions out. The product owner (simulated) holds an answer sheet
and answers only what is asked. Hidden tests check the owner's decisions."""
VAGUE = {}
VAGUE["latefee"] = dict(
    request="write late_fee for the library: how much someone owes when they bring an item back late. books and DVDs have different daily fees, "
            "there's a cap, and we shouldn't charge for days the library is closed. amounts in integer pence.",
    interface="def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int",
    sheet="""- Daily fee: book 20 pence per day, DVD 100 pence per day. item_type values are exactly "book" and "dvd" (lowercase).
- Cap per item: book 1000 pence, DVD 3000 pence.
- Days that don't count: every Sunday, plus any date in the closed set.
- Grace: if the item comes back 1 or 2 counted days late, the fee is 0; from 3 counted days late, ALL counted late days are charged (grace included).
- If the due date itself is a closed day or a Sunday, the due date moves forward to the next open day before counting.
- Returned on or before the due date: 0.
- Any other item_type raises ValueError.""",
)
VAGUE["shipping"] = dict(
    request="write ship_cost(weight_g, country, express=False) for our parcel service, returns integer pence. "
            "price depends on weight and where it's going, express costs more, and there's a weight limit.",
    interface="def ship_cost(weight_g: int, country: str, express: bool = False) -> int",
    sheet="""- UK ("GB"): 350 pence for the first 1000 g (anything from 1 g to 1000 g), then 100 pence for each started 500 g above 1000 g (1001 g = 450).
- EU countries (only these codes count as EU: "FR", "DE", "ES", "IT", "NL", "IE"): exactly double the UK price.
- Every other country: triple the UK price.
- Express: +50% of the price, rounded UP to the penny; express is only available for GB (express to anywhere else raises ValueError).
- Weight limit 30000 g: heavier raises ValueError. Weight 0 or negative raises ValueError.
- Country codes are case-insensitive ("gb" works).""",
)
VAGUE["password"] = dict(
    request="write password_ok(password, username) that returns True if a new password meets our policy. "
            "the usual stuff: long enough, not too predictable, nothing to do with the username.",
    interface="def password_ok(password: str, username: str) -> bool",
    sheet="""- Length: at least 12 characters and at most 64.
- Must contain at least one letter AND at least one digit. Symbols are NOT required.
- Must not contain the username anywhere, case-insensitive (only check if the username is at least 3 characters long).
- Must not have the same character 3 or more times in a row ("aaa" fails, "aa" is fine).
- Spaces are allowed anywhere, including passphrases like "correct horse 42 battery".
- Not allowed if it is (case-insensitive) one of: "password1234", "qwerty123456", "letmein12345".
- Non-ASCII letters (é, ü) count as letters.""",
)
VORDER = ["latefee", "shipping", "password"]
