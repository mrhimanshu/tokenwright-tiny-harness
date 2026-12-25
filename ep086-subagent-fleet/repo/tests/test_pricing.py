import unittest
from harbor.pricing.money import to_cents, apply_margin, split_evenly
from harbor.pricing.fx import convert
from harbor.pricing.tax import vat_cents


class Money(unittest.TestCase):
    def test_to_cents(self):
        self.assertEqual(to_cents("12.34"), 1234)
        self.assertEqual(to_cents("7.5"), 750)

    def test_margin(self):
        self.assertEqual(apply_margin(1000, 120), 1012)

    def test_split(self):
        self.assertEqual(split_evenly(100, 3), [34, 33, 33])


class Tax(unittest.TestCase):
    def test_vat_round_half_up(self):
        self.assertEqual(vat_cents(1999, "NO"), 500)     # 499.75 -> 500

    def test_vat_simple(self):
        self.assertEqual(vat_cents(1000, "DE"), 190)

    def test_vat_gb(self):
        self.assertEqual(vat_cents(1234, "GB"), 247)     # 246.8 -> 247


class Fx(unittest.TestCase):
    def test_convert(self):
        self.assertEqual(convert(1000, "EUR"), 931)
