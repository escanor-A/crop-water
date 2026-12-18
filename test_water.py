"""Tests for the water maths. No network needed.

    python -m unittest -v test_water
"""

import unittest

from water import FEDDAN_M2, crop_need_mm, cubic_metres, irrigation_mm


class CropNeedTests(unittest.TestCase):
    def test_reference_crop_is_et0(self):
        self.assertAlmostEqual(crop_need_mm(2.04, 1.0), 2.04)

    def test_crop_coefficient_scales_it(self):
        self.assertAlmostEqual(crop_need_mm(2.0, 1.15), 2.3)

    def test_zero_or_negative_kc_is_rejected(self):
        for kc in (0, -1):
            with self.assertRaises(ValueError):
                crop_need_mm(2.0, kc)


class IrrigationTests(unittest.TestCase):
    def test_rain_covers_part_of_the_need(self):
        self.assertAlmostEqual(irrigation_mm(3.0, 1.0, 1.0), 2.0)

    def test_rain_above_need_means_no_irrigation(self):
        self.assertAlmostEqual(irrigation_mm(2.0, 5.0, 1.0), 0.0)

    def test_no_rain_is_the_whole_need(self):
        self.assertAlmostEqual(irrigation_mm(2.72, 0.0, 1.0), 2.72)


class AreaTests(unittest.TestCase):
    def test_one_mm_over_one_feddan(self):
        # 1 mm over 4200.83 m2 is 4.20083 m3
        self.assertAlmostEqual(cubic_metres(1.0), 4.20083)

    def test_the_feddan_constant(self):
        self.assertAlmostEqual(FEDDAN_M2, 4200.83)

    def test_area_scales(self):
        self.assertAlmostEqual(cubic_metres(1.0, 2 * FEDDAN_M2), 8.40166)

    def test_negative_depth_is_rejected(self):
        with self.assertRaises(ValueError):
            cubic_metres(-1.0)


if __name__ == "__main__":
    unittest.main()
