import unittest
import importlib.util
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_file_location("prices", Path(__file__).parents[1] / "custom_components/tibber_energy_prices/prices.py")
prices = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prices)

class PricesTest(unittest.TestCase):
    def test_verified_tariffs(self):
        for tariff, expected in [(0.464, 0.998), (0.314, 0.848)]:
            start, values = prices.parse_item({"time":"2026-12-07T12:00:00+01:00",
                "consumption":{"price":1.2,"subsidizedPrice":0.534,"thirdPartyPrice":tariff,"vatPercent":25}})
            self.assertEqual(values["effective"], expected)
            self.assertEqual(prices.current({start:values}, start), values)
            self.assertIsNone(prices.current({start:values}, start + timedelta(minutes=15)))

    def test_no_subsidy(self):
        _, values = prices.parse_item({"time":"2026-12-07T12:00:00Z","consumption":{"price":-0.2}})
        self.assertEqual(values["effective"], -0.2)

    def test_repeated_hour(self):
        rows = dict(prices.parse_item({"time":f"2026-10-25T02:00:00+0{offset}:00","consumption":{"price":1}})
                    for offset in (1,2))
        self.assertEqual(len(rows),2)
        tz = ZoneInfo("Europe/Oslo")
        self.assertEqual(len(prices.day_prices(rows, datetime(2026,10,25).date(),tz,"effective")),2)

    def test_invalid_price(self):
        with self.assertRaises(ValueError):
            prices.parse_item({"time":"2026-12-07T12:00:00Z","consumption":{"price":"NaN"}})
