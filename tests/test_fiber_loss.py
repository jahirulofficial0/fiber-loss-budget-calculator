import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fiber_loss import calculate, main  # noqa: E402


class TestCalculate(unittest.TestCase):
    def test_simple_link_passes(self):
        # 10 km @1310nm = 3.5 dB, 2 connectors = 1.0 dB, total 4.5 dB
        r = calculate(distance_km=10, wavelength_nm=1310, connectors=2)
        self.assertEqual(r.fiber_loss_db, 3.5)
        self.assertEqual(r.connector_loss_db, 1.0)
        self.assertEqual(r.total_loss_db, 4.5)
        self.assertEqual(r.rx_power_dbm, -4.5)
        self.assertEqual(r.verdict, "PASS")

    def test_gpon_splitter_link(self):
        # 5 km @1490 = 1.25, 4 connectors = 2.0, 4 splices = 0.4,
        # 1:32 splitter = 17.1 -> total 20.75 dB; TX +3 -> RX -17.75
        r = calculate(distance_km=5, wavelength_nm=1490, connectors=4,
                      splices=4, splitter_ratio=32, tx_power_dbm=3)
        self.assertEqual(r.total_loss_db, 20.75)
        self.assertEqual(r.rx_power_dbm, -17.75)
        self.assertEqual(r.margin_db, 10.25)
        self.assertEqual(r.verdict, "PASS")

    def test_marginal_when_margin_below_safety(self):
        r = calculate(distance_km=60, wavelength_nm=1310, connectors=2,
                      tx_power_dbm=0, receiver_sensitivity_dbm=-28)
        # total = 21 + 1 = 22 dB, margin = 6 dB -> PASS; push further:
        self.assertEqual(r.verdict, "PASS")
        r2 = calculate(distance_km=75, wavelength_nm=1310, connectors=2)
        # total = 26.25 + 1 = 27.25, margin = 0.75 -> MARGINAL
        self.assertEqual(r2.verdict, "MARGINAL")

    def test_fail_when_below_sensitivity(self):
        r = calculate(distance_km=100, wavelength_nm=1310, connectors=2)
        self.assertEqual(r.verdict, "FAIL")
        self.assertLess(r.margin_db, 0)

    def test_custom_attenuation(self):
        r = calculate(distance_km=2, attenuation_db_per_km=0.5, connectors=0)
        self.assertEqual(r.total_loss_db, 1.0)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            calculate(distance_km=-1)
        with self.assertRaises(ValueError):
            calculate(distance_km=1, wavelength_nm=999)
        with self.assertRaises(ValueError):
            calculate(distance_km=1, splitter_ratio=3)
        with self.assertRaises(ValueError):
            calculate(distance_km=1, connectors=-2)

    def test_cli_exit_codes(self):
        self.assertEqual(main(["--distance-km", "5"]), 0)
        self.assertEqual(main(["--distance-km", "200"]), 1)


if __name__ == "__main__":
    unittest.main()
