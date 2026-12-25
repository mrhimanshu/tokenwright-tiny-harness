from harbor.pricing.money import apply_margin

RATES = {"EUR": 0.92, "GBP": 0.79, "NOK": 10.6}


def convert(cents_usd, ccy, margin_bp=120):
    return apply_margin(round(cents_usd * RATES[ccy]), margin_bp)
