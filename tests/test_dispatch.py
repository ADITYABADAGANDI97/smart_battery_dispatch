"""Unit tests for the dispatch engine. Run: python -m pytest tests/ -q"""
import unittest

from src.battery import Battery
from src.dispatch import perfect_foresight_dispatch, threshold_dispatch


class TestBattery(unittest.TestCase):
    def test_soc_bounds_respected(self):
        b = Battery(capacity_kwh=10, power_kw=5)
        b.charge(b.max_charge_in())
        self.assertLessEqual(b.soc_kwh, 10.0 + 1e-9)
        b.discharge(b.max_discharge_out())
        self.assertGreaterEqual(b.soc_kwh, -1e-9)

    def test_invalid_operations_raise(self):
        b = Battery(capacity_kwh=10, power_kw=5)
        with self.assertRaises(ValueError):
            b.discharge(1.0)  # empty battery
        with self.assertRaises(ValueError):
            b.charge(-1.0)

    def test_efficiency_loss(self):
        b = Battery(capacity_kwh=10, power_kw=10, roundtrip_efficiency=0.81)  # eta=0.9
        b.charge(10.0)
        self.assertAlmostEqual(b.soc_kwh, 9.0)  # 10 * 0.9


class TestDispatch(unittest.TestCase):
    PRICES = [10, 10, 10, 100, 100, 10, 10, 200, 10, 10, 10, 10]

    def test_constraints_hold_every_hour(self):
        for fn in (threshold_dispatch, perfect_foresight_dispatch):
            log, _ = fn(self.PRICES, Battery(capacity_kwh=10, power_kw=5))
            for r in log:
                self.assertGreaterEqual(r["soc_kwh"], -1e-6)
                self.assertLessEqual(r["soc_kwh"], 10.0 + 1e-6)
                self.assertLessEqual(r["charge_kwh"], 5.0 + 1e-6)
                self.assertLessEqual(r["discharge_kwh"], 5.0 + 1e-6)

    def test_perfect_foresight_beats_threshold(self):
        _, th_rev = threshold_dispatch(self.PRICES, Battery(capacity_kwh=10, power_kw=5))
        _, pf_rev = perfect_foresight_dispatch(self.PRICES, Battery(capacity_kwh=10, power_kw=5))
        self.assertGreaterEqual(pf_rev, th_rev)

    def test_arbitrage_happens(self):
        log, rev = perfect_foresight_dispatch(self.PRICES, Battery(capacity_kwh=10, power_kw=5))
        self.assertGreater(rev, 0)
        discharged_hours = [r["hour"] for r in log if r["discharge_kwh"] > 0]
        self.assertIn(7, discharged_hours)  # the 200 EUR/MWh spike gets served

    def test_negative_prices_profitable_to_charge(self):
        prices = [-50.0] * 2 + [50.0] * 2
        _, rev = perfect_foresight_dispatch(prices, Battery(capacity_kwh=10, power_kw=5))
        self.assertGreater(rev, 0)  # paid to charge, then sells high


if __name__ == "__main__":
    unittest.main()
