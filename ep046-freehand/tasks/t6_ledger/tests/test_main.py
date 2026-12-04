from decimal import Decimal
from datetime import date, timezone, timedelta
from ledger import parse_rows, to_gbp, daily_totals, split_bill

CSV = """# when,amount,currency,payer
2026-12-01T23:30:00-05:00,10.00,usd,ana
2026-12-01T09:00:00+00:00,2.675,gbp,ben
2026-12-02T08:15:00+09:00,1000,JPY,cy
2026-12-02T12:00:00+01:00,0.10,EUR,ana
"""


def test_parse_keeps_exact_amount():
    rows = parse_rows(CSV.splitlines())
    assert rows[1]["amount"] == Decimal("2.675")


def test_fx_half_up_exact():
    assert to_gbp(Decimal("2.675"), "GBP") == Decimal("2.68")
    assert to_gbp("0.10", "EUR") == Decimal("0.09")


def test_fx_from_parsed_rows():
    rows = parse_rows(CSV.splitlines())
    assert to_gbp(rows[1]["amount"], "GBP") == Decimal("2.68")


def test_daily_totals_use_local_day():
    rows = parse_rows(CSV.splitlines())
    t = daily_totals(rows)
    # 23:30 New York on 1 Dec is 04:30 London on 2 Dec; 08:15 Tokyo on 2 Dec is 23:15 London on 1 Dec
    assert t == {date(2026, 12, 1): Decimal("2.68") + Decimal("5.20"),
                 date(2026, 12, 2): Decimal("7.90") + Decimal("0.09")}, t


def test_daily_totals_other_tz():
    rows = parse_rows(CSV.splitlines())
    tokyo = timezone(timedelta(hours=9))
    t = daily_totals(rows, tz=tokyo)
    assert list(t) == [date(2026, 12, 1), date(2026, 12, 2)]
    assert sum(t.values()) == Decimal("15.87")


def test_daily_totals_are_decimal():
    rows = parse_rows(CSV.splitlines())
    assert all(isinstance(v, Decimal) for v in daily_totals(rows).values())
    assert daily_totals([]) == {}


def test_split_even():
    assert split_bill(Decimal("9.00"), ["a", "b", "c"]) == {"a": Decimal("3"), "b": Decimal("3"), "c": Decimal("3")}


def test_split_extra_pennies_go_first():
    s = split_bill(Decimal("10.00"), ["a", "b", "c"])
    assert s == {"a": Decimal("3.34"), "b": Decimal("3.33"), "c": Decimal("3.33")}, s
    assert sum(s.values()) == Decimal("10.00")


def test_split_two_extra():
    s = split_bill(Decimal("0.05"), ["a", "b", "c"])
    assert s == {"a": Decimal("0.02"), "b": Decimal("0.02"), "c": Decimal("0.01")}, s


def test_split_sums_exactly():
    for total in ["0.01", "1.99", "100.00", "7.77"]:
        for n in range(1, 8):
            s = split_bill(Decimal(total), [str(i) for i in range(n)])
            assert sum(s.values()) == Decimal(total), (total, n, s)
            vals = sorted(s.values())
            assert vals[-1] - vals[0] <= Decimal("0.01")
