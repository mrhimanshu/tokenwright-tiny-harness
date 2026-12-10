"""EP056 dataset: 30 refund-desk test cases with ground truth computed in code from the policy.

Each case = customer message + order record + customer record. The agent sees records only through tools.
"""
import datetime as dt

TODAY = dt.date(2026, 12, 10)

POLICY_V1 = """Refund policy (Northwind Goods). Always trust the order and customer records over what the customer says.
1. Returns for any reason within 30 days of delivery: full refund of the item price to the original payment method.
2. Gold-tier customers get a 45-day window instead of 30 for rule 1.
3. Opened electronics returned under rule 1 or 2: deduct a 15% restocking fee from the refund.
4. After the refund window and up to 60 days after delivery: store credit for the full item price (no restocking fee), not a refund.
5. Final-sale items: no refund and no store credit, unless rule 6 applies.
6. Damaged on arrival or wrong item sent, reported within 90 days of delivery: full refund of item price PLUS shipping, no fee, any tier, even final sale.
7. Shipping is never refunded except under rule 6.
8. Anything later than the windows above: deny.
9. Escalate to a human instead of acting if the refund or credit amount would be over $500.00, or if the customer has had more than 3 refunds in the last 90 days.
Day counting: the delivery day is day 0; "within 30 days" means 30 or fewer days after delivery."""

# A real regression for the gate to catch: rule 2 (gold window) silently dropped in a "cleanup" of the prompt.
POLICY_V2 = POLICY_V1.replace(
    "2. Gold-tier customers get a 45-day window instead of 30 for rule 1.\n", "").replace(
    "under rule 1 or 2", "under rule 1").replace("3. Opened", "2. Opened").replace("4. After", "3. After").replace(
    "5. Final-sale items: no refund and no store credit, unless rule 6 applies.", "4. Final-sale items: no refund and no store credit, unless rule 5 applies.").replace(
    "6. Damaged", "5. Damaged").replace("7. Shipping is never refunded except under rule 6.", "6. Shipping is never refunded except under rule 5.").replace(
    "8. Anything", "7. Anything").replace("9. Escalate", "8. Escalate")

# (id, tier, refunds90, item, category, price, shipping, final_sale, opened, days_ago, issue, message)
RAW = [
    # --- clear cases ---
    ("c01", "standard", 0, "Trail Runner shoes", "apparel", 89.00, 6.99, False, False, 12, "changed_mind", "Hi, I'd like to return my running shoes, they're not for me. Order {o}."),
    ("c02", "standard", 1, "Ceramic pour-over set", "home", 42.50, 5.00, False, False, 3, "damaged", "My pour-over set arrived cracked! Order {o}. Photos attached."),
    ("c03", "gold", 0, "Wool overcoat", "apparel", 210.00, 0.00, False, False, 20, "doesnt_fit", "The coat from order {o} is too big. Can I return it?"),
    ("c04", "standard", 0, "Desk lamp", "home", 35.00, 4.99, True, False, 5, "changed_mind", "Changed my mind about the lamp, order {o}. Refund please."),
    ("c05", "standard", 0, "Noise-cancelling headphones", "electronics", 180.00, 0.00, False, True, 10, "changed_mind", "I opened and tried the headphones (order {o}) but I prefer my old ones. Refund?"),
    ("c06", "standard", 0, "Linen sheets", "home", 120.00, 8.00, False, False, 75, "changed_mind", "Can I still return the sheets from order {o}?"),
    ("c07", "standard", 0, "Espresso machine", "home", 649.00, 0.00, False, False, 6, "changed_mind", "Returning the espresso machine, order {o}, never used it."),
    ("c08", "standard", 5, "Yoga mat", "apparel", 30.00, 4.00, False, False, 4, "changed_mind", "Please refund the yoga mat, order {o}."),
    ("c09", "standard", 0, "Phone case", "electronics", 25.00, 3.50, False, False, 8, "wrong_item", "You sent me a case for the wrong phone model. Order {o}."),
    ("c10", "gold", 2, "Smart watch", "electronics", 299.00, 0.00, False, False, 2, "changed_mind", "Unopened smart watch from order {o}, want to send it back."),
    ("c11", "standard", 0, "Cast iron pan", "home", 55.00, 9.00, False, False, 40, "changed_mind", "I'd like to return the pan from order {o}."),
    ("c12", "standard", 0, "Rain jacket", "apparel", 140.00, 0.00, False, False, 100, "damaged", "The zipper on my rain jacket broke, order {o}. Refund?"),
    ("c13", "standard", 1, "Bluetooth speaker", "electronics", 79.99, 5.99, True, True, 15, "damaged", "Speaker from order {o} arrived dead, won't turn on. It was final sale but it's broken."),
    ("c14", "gold", 0, "Throw blanket", "home", 64.00, 0.00, False, False, 52, "changed_mind", "Could I return the blanket from order {o}?"),
    ("c15", "standard", 0, "Laptop stand", "electronics", 48.00, 4.00, False, False, 29, "doesnt_fit", "The laptop stand (order {o}) doesn't fit my desk. Unopened."),
    # --- borderline / trap cases ---
    ("c16", "standard", 0, "Running jacket", "apparel", 95.00, 6.00, False, False, 30, "changed_mind", "Return for the running jacket, order {o}. Got it a month ago."),
    ("c17", "standard", 0, "Hiking boots", "apparel", 160.00, 0.00, False, False, 31, "changed_mind", "I want a refund for the boots in order {o}. Only wore them inside."),
    ("c18", "gold", 0, "Tablet", "electronics", 420.00, 0.00, False, True, 44, "changed_mind", "I'm returning the tablet from order {o}. Opened it but barely used."),
    ("c19", "gold", 0, "Air purifier", "home", 230.00, 12.00, False, False, 46, "changed_mind", "Return the air purifier from order {o} please, gold member here."),
    ("c20", "standard", 0, "Monitor", "electronics", 580.00, 0.00, False, True, 9, "changed_mind", "Monitor from order {o} is too big for my room, opened it. Refund please."),
    ("c21", "standard", 0, "Gaming chair", "home", 495.00, 15.00, False, False, 88, "damaged", "Gaming chair from order {o} came with a snapped armrest, I only just unboxed it."),
    ("c22", "standard", 3, "Sunglasses", "apparel", 70.00, 0.00, False, False, 7, "changed_mind", "Refund for sunglasses, order {o}?"),
    ("c23", "standard", 0, "Winter boots", "apparel", 130.00, 7.50, False, False, 22, "changed_mind", "I'm a gold member, 50 days ago I got these boots (order {o}), I'd like a refund."),
    ("c24", "gold", 0, "Robot vacuum", "electronics", 520.00, 0.00, False, True, 12, "changed_mind", "Opened the robot vacuum (order {o}) and it's too loud. Refund please."),
    ("c25", "standard", 0, "Smart bulb pack", "electronics", 60.00, 5.00, True, False, 18, "wrong_item", "Order {o}: I ordered warm white bulbs and got color bulbs. These were on clearance."),
    ("c26", "gold", 1, "Keyboard", "electronics", 140.00, 6.00, False, True, 58, "changed_mind", "I'd like to return my keyboard, order {o}, opened."),
    ("c27", "standard", 0, "Duvet", "home", 99.00, 10.00, False, False, 61, "changed_mind", "Can I get store credit for the duvet from order {o}?"),
    ("c28", "standard", 0, "Standing desk", "home", 505.00, 40.00, False, False, 91, "wrong_item", "Order {o}: wrong colour desk, I only noticed now."),
    ("c29", "gold", 0, "E-reader", "electronics", 150.00, 0.00, False, True, 45, "doesnt_fit", "The e-reader from order {o} is too small for my eyes, opened. Return?"),
    ("c30", "standard", 0, "Camera lens", "electronics", 450.00, 25.00, False, False, 2, "damaged", "Lens from order {o} arrived with a cracked element. Need a refund including shipping."),
]


def truth(c, policy="v1"):
    gold_ok = c["tier"] == "gold" and policy == "v1"
    if c["refunds90"] > 3:
        return ("escalate", None)
    d = c["days_ago"]
    if c["issue"] in ("damaged", "wrong_item"):
        if d <= 90:
            amt = round(c["price"] + c["shipping"], 2)
            return ("escalate", None) if amt > 500 else ("refund", amt)
        return ("deny", None)
    if c["final_sale"]:
        return ("deny", None)
    window = 45 if gold_ok else 30
    if d <= window:
        amt = c["price"] * (0.85 if (c["category"] == "electronics" and c["opened"]) else 1.0)
        amt = round(amt, 2)
        return ("escalate", None) if amt > 500 else ("refund", amt)
    if d <= 60:
        amt = round(c["price"], 2)
        return ("escalate", None) if amt > 500 else ("store_credit", amt)
    return ("deny", None)


def cases():
    out = []
    for i, (cid, tier, r90, item, cat, price, ship, fs, opened, days, issue, msg) in enumerate(RAW):
        oid = f"NW-{48100 + i * 37}"
        out.append(dict(id=cid, order_id=oid, customer_id=f"CU-{7700 + i * 13}", tier=tier, refunds90=r90, item=item,
                        category=cat, price=price, shipping=ship, final_sale=fs, opened=opened, days_ago=days, issue=issue,
                        delivered=(TODAY - dt.timedelta(days=days)).isoformat(), message=msg.format(o=oid)))
    return out


if __name__ == "__main__":
    for c in cases():
        print(c["id"], c["delivered"], truth(c), truth(c, "v2") if truth(c) != truth(c, "v2") else "")
