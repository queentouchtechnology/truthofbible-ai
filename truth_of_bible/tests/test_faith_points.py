"""Faith Points: coupon prices and How it works text from TOB Rewards Settings (no site needed).

    python -m unittest truth_of_bible.tests.test_faith_points
"""

import sys
import types
import unittest

sys.modules.setdefault("frappe", types.ModuleType("frappe"))

from truth_of_bible.rewards import config  # noqa: E402


class CouponPrice(unittest.TestCase):
	def test_quarter_percent_per_point(self):
		self.assertEqual([config.points_for(p, 0.25) for p in (10, 20, 35)], [40, 80, 140])

	def test_rounds_up(self):
		self.assertEqual(config.points_for(0.3, 0.25), 2)
		self.assertEqual(config.points_for(12.5, 0.25), 50)

	def test_zero_rate_is_free_never_crashes(self):
		self.assertEqual(config.points_for(10, 0), 0)


class HowItWorks(unittest.TestCase):
	def test_fills_numbers(self):
		c = {"xp_per_point": 25, "percent_per_point": 0.25, "shop_name": "Shop",
			 "tiers": [{"percent": 10.0, "points": 40}],
			 "how_it_works": "Turn in | Every {xp_per_point} XP = 1 point\n\nCoupons | {percent_per_point}% · {example_points} at {shop}"}
		steps = config.how_it_works(c)
		self.assertEqual(steps[0], {"title": "Turn in", "text": "Every 25 XP = 1 point"})
		self.assertEqual(steps[1]["text"], "0.25% · 40 points = 10% off at Shop")

	def test_empty(self):
		self.assertEqual(config.how_it_works({"xp_per_point": 25, "percent_per_point": 0.25, "shop_name": "", "tiers": [],
											  "how_it_works": ""}), [])


if __name__ == "__main__":
	unittest.main()
