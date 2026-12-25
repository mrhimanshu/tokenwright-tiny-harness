def apply_events(events):
    stock = {}; back = []; errors = []
    order = sorted(range(len(events)), key=lambda i: (events[i]["ts"], i))
    def add(loc, sku, q): stock.setdefault(loc, {}); stock[loc][sku] = stock[loc].get(sku, 0) + q
    def have(loc, sku): return stock.get(loc, {}).get(sku, 0)
    for i in order:
        e = events[i]; t = e.get("type"); q = e.get("qty"); sku = str(e.get("sku", "")).strip().upper()
        okq = isinstance(q, int) and not isinstance(q, bool) and (q > 0 or (t == "adjust" and q == 0))
        if t not in ("receive", "ship", "return", "adjust", "transfer") or not okq: errors.append(i); continue
        if t == "receive":
            for b in back:
                if q == 0: break
                if b["sku"] == sku:
                    f = min(q, b["qty"]); b["qty"] -= f; q -= f
            back[:] = [b for b in back if b["qty"] > 0]
            if q: add(e["loc"], sku, q)
        elif t == "ship":
            h = have(e["loc"], sku); s = min(h, q)
            if s: add(e["loc"], sku, -s)
            if q > s: back.append({"sku": sku, "qty": q - s})
        elif t == "return": add("RETURNS", sku, q)
        elif t == "adjust": stock.setdefault(e["loc"], {})[sku] = q
        elif t == "transfer":
            if have(e["src"], sku) < q: errors.append(i); continue
            add(e["src"], sku, -q); add(e["dst"], sku, q)
    out = {l: {k: v for k, v in d.items() if v} for l, d in stock.items()}
    return {"stock": {l: d for l, d in out.items() if d}, "backorders": back, "errors": sorted(errors)}
