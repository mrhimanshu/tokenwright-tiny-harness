import unittest
from harbor.shipping.carrier import CarrierClient


class Carrier(unittest.TestCase):
    def test_book(self):
        self.assertIn("timeout", CarrierClient("dev").book("p1"))
