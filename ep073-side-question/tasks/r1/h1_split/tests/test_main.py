from decimal import Decimal as D
from billing.split import line_total, bill_total, split_even, split_weighted

def test_line_simple(): assert line_total("10.00", 2, "0.20") == D("24.00")
def test_line_tax_rounds_per_line(): assert line_total("1.05", 1, "0.075") == D("1.13")
def test_bill_tip(): assert bill_total([("20.00", 1, "0.10"), ("5.50", 2, "0.10")], 15) == D("38.75")
def test_split_even_exact(): assert split_even("10.00", 4) == [D("2.50")] * 4
def test_split_even_remainder(): assert split_even("10.00", 3) == [D("3.34"), D("3.33"), D("3.33")]
def test_split_weighted_sum(): assert sum(split_weighted("100.00", [1, 1, 1])) == D("100.00")
def test_split_weighted_values(): assert split_weighted("2.00", [1, 1, 1]) == [D("0.67"), D("0.67"), D("0.66")]
