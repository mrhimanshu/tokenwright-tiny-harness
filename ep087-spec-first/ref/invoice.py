def checkout(lines, coupon=None, country='GB'):
    q = {}; price = {}
    for l in lines:
        if l["qty"] <= 0: continue
        q[l["sku"]] = q.get(l["sku"], 0) + l["qty"]; price[l["sku"]] = l["unit_pence"]
    sub = sum(q[s] * price[s] for s in q)
    disc = sum((q[s] * price[s] * 5) // 100 for s in q if q[s] >= 10)
    c = (coupon or "").strip().upper()
    if c not in ("", "SAVE10", "FREESHIP"): raise ValueError("unknown coupon")
    if c == "SAVE10": disc += min(2000, ((sub - disc) * 10) // 100)
    goods = sub - disc
    ship = 0 if (not q or goods >= 5000 or c == "FREESHIP") else 499
    vat = ((goods + ship) * 20 * 2 + 100) // 200 if country == "GB" else 0
    return dict(subtotal=sub, discount=disc, shipping=ship, vat=vat, total=goods + ship + vat)
