VAT = {"DE": 19, "FR": 20, "GB": 20, "NO": 25, "SE": 25}


def vat_cents(net_cents, country):
    rate = VAT.get(country, 0)
    return net_cents * rate // 100          # truncates: finance wants half-up rounding
