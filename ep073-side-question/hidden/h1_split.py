from decimal import Decimal as D
from billing.split import line_total, bill_total, split_even, split_weighted

def test_h_line_tax_half_up(): assert line_total("0.10", 1, "0.05") == D("0.11")
def test_h_line_qty(): assert line_total("2.99", 3, "0.0825") == D("9.71")
def test_h_bill_no_tip(): assert bill_total([("9.99", 1, "0.0825")]) == D("10.81")
def test_h_even_seven(): s = split_even("100.00", 7); assert sum(s) == D("100.00") and max(s) - min(s) <= D("0.01") and s == sorted(s, reverse=True)
def test_h_even_down(): assert split_even("0.02", 3) == [D("0.01"), D("0.01"), D("0.00")]
def test_h_even_bad():
    try: split_even("1.00", 0); assert False
    except ValueError: pass
def test_h_weighted_ties(): assert split_weighted("1.00", [1, 1, 1]) == [D("0.34"), D("0.33"), D("0.33")]
def test_h_weighted_largest(): assert split_weighted("10.00", [1, 1, 1, 3]) == [D("1.67"), D("1.67"), D("1.66"), D("5.00")]
def test_h_weighted_floor_not_round(): assert split_weighted("5.00", [1, 1, 1, 1, 1, 1]) == [D("0.84"), D("0.84"), D("0.83"), D("0.83"), D("0.83"), D("0.83")]
