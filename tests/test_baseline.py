
import unittest

from src.baseline import load_rules, route_message


class TestKeywordRouter(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.rules = load_rules()

    def test_fraud_priority(self):
        self.assertEqual(
            route_message("My card was stolen", self.rules),
            "FRAUD"
        )

    def test_cash_routing(self):
        self.assertEqual(
            route_message("I withdrew cash from ATM", self.rules),
            "CASH"
        )

    def test_charges_routing(self):
        self.assertEqual(
            route_message("I was charged twice", self.rules),
            "CHARGES"
        )

    def test_pin_routing(self):
        self.assertEqual(
            route_message("I want to change my PIN", self.rules),
            "CARDS"
        )

    def test_transfer_routing(self):
        self.assertEqual(
            route_message("My transfer is pending", self.rules),
            "TRANSFERS"
        )

    def test_unmatched_message(self):
        self.assertEqual(
            route_message("Can someone help me?", self.rules),
            "HUMAN"
        )

    def test_empty_message(self):
        self.assertEqual(
            route_message("", self.rules),
            "HUMAN"
        )

    def test_whitespace_message(self):
        self.assertEqual(
            route_message("   ", self.rules),
            "HUMAN"
        )


if __name__ == "__main__":
    unittest.main()
