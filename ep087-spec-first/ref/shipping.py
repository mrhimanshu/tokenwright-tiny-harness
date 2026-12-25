def ship_cost(weight_g, country, express=False):
    c = country.upper()
    if weight_g <= 0 or weight_g > 30000: raise ValueError
    if express and c != "GB": raise ValueError
    extra = max(0, weight_g - 1000); p = 350 + 100 * (-(-extra // 500))
    if c in ("FR", "DE", "ES", "IT", "NL", "IE"): p *= 2
    elif c != "GB": p *= 3
    if express: p = p + -(-p // 2)
    return p
