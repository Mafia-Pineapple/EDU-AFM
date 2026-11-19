import unittest

import numpy as np

from coarse_approach.simulation import SimulatedSample, SimulatedScan
from coarse_approach.ui.surface_view import height_colours, surface_data


class SampleTests(unittest.TestCase):
    def test_pads_stand_a_step_above_the_gaps_between_them(self):
        sample = SimulatedSample(tilt_nm=0, particle_nm=0)
        on_pad = sample.height_nm(1.25, 1.25)           # a quarter pitch in: the middle of a pad
        in_gap = sample.height_nm(3.75, 3.75)
        self.assertAlmostEqual(float(on_pad - in_gap), sample.step_nm, delta=5)

    def test_particle_is_the_tallest_feature(self):
        sample = SimulatedSample()
        x, y = np.meshgrid(np.linspace(0, 20, 201), np.linspace(0, 20, 201))
        heights = sample.height_nm(x, y)
        row, column = np.unravel_index(heights.argmax(), heights.shape)
        self.assertAlmostEqual(x[row, column], 0.62 * sample.size_um, delta=0.5)
        self.assertAlmostEqual(y[row, column], 0.41 * sample.size_um, delta=0.5)


class ScanTests(unittest.TestCase):
    def test_scan_fills_one_line_per_step_and_then_stops(self):
        scan = SimulatedScan(lines=4, points=8)
        self.assertTrue(np.isnan(scan.heights_nm).all())
        self.assertEqual(scan.scan_line(), 0)
        self.assertFalse(np.isnan(scan.heights_nm[0]).any())
        self.assertTrue(np.isnan(scan.heights_nm[1:]).all())
        self.assertEqual([scan.scan_line() for _ in range(3)], [1, 2, 3])
        self.assertTrue(scan.done)
        self.assertIsNone(scan.scan_line())

    def test_same_seed_gives_the_same_scan_and_restart_repeats_it(self):
        first, second = SimulatedScan(lines=3, points=5), SimulatedScan(lines=3, points=5)
        for scan in (first, second):
            while not scan.done:
                scan.scan_line()
        np.testing.assert_array_equal(first.heights_nm, second.heights_nm)
        kept = first.heights_nm.copy()
        first.restart()
        self.assertTrue(np.isnan(first.heights_nm).all())
        while not first.done:
            first.scan_line()
        np.testing.assert_array_equal(first.heights_nm, kept)

    def test_noise_free_scan_matches_the_sample(self):
        sample = SimulatedSample()
        scan = SimulatedScan(sample, lines=3, points=5, noise_nm=0)
        scan.scan_line()
        scan.scan_line()
        np.testing.assert_allclose(scan.heights_nm[1], sample.height_nm(np.linspace(0, 20, 5), 10.0))


class SurfaceDataTests(unittest.TestCase):
    def test_nothing_to_draw_before_the_first_line(self):
        self.assertIsNone(surface_data(np.full((3, 3), np.nan)))

    def test_levels_span_zero_to_one_and_unscanned_lines_are_flat_and_grey(self):
        heights = np.array([[10.0, 30.0], [20.0, 20.0], [np.nan, np.nan]])
        level, colours = surface_data(heights)
        np.testing.assert_allclose(level, [[0, 1], [0.5, 0.5], [0, 0]])
        self.assertEqual(colours.shape, (3, 2, 4))
        self.assertEqual(colours[2, 0, 0], colours[2, 0, 1])                # grey: red equals green
        self.assertNotEqual(colours[0, 0, 0], colours[0, 0, 1])             # scanned: coloured

    def test_heights_are_drawn_in_pink(self):
        for level in (0.2, 0.5, 0.8):
            red, green, blue, _ = height_colours(level)
            self.assertGreater(red, blue)
            self.assertGreater(blue, green)

    def test_higher_is_brighter(self):
        brightness = height_colours(np.linspace(0, 1, 11))[:, :3].sum(axis=1)
        self.assertTrue((np.diff(brightness) > 0).all())
