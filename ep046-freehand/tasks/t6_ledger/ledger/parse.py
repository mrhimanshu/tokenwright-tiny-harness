"""Parse CSV lines: when(ISO 8601 with offset),amount,currency,payer"""
from datetime import datetime
from decimal import Decimal


def parse_rows(lines):
    rows = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        when, amount, cur, payer = [p.strip() for p in line.split(",")]
        rows.append({"when": datetime.fromisoformat(when), "amount": float(amount),
                     "currency": cur.upper(), "payer": payer})
    return rows
