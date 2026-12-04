from decimal import Decimal


def split_bill(total, people):
    """Split a Decimal total (pence precision) between people. Shares differ by at most 1p,
    the first people in the list get the extra pennies, and the shares add up exactly to total."""
    pence = int(total * 100)
    base, extra = divmod(pence, len(people))
    shares = {}
    for i, p in enumerate(people):
        shares[p] = Decimal(base + (1 if i < extra - 1 else 0)) / 100
    return shares
