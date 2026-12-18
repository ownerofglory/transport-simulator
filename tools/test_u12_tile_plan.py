import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('u12_tile_plan', Path(__file__).with_name('plan-stuttgart-u12-tiles.py'))
planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(planner)


class TilePlanTest(unittest.TestCase):
    def test_odd_easting_even_northing_grid_and_boundary(self):
        tiles = planner.lgl_tile_origins([(508_900, 5_398_200), (509_100, 5_398_200)], 1)
        self.assertEqual(tiles, [(507, 5398), (509, 5398)])

    def test_full_feed_route_has_origin_and_terminus_coverage(self):
        plan = planner.plan('public/data/routes-stadtbahn.json')
        self.assertGreater(plan['routeLengthM'], 20_000)
        self.assertGreater(len(plan['tiles']), 10)
        self.assertTrue(all(t['eastingKm'] % 2 == 1 and t['northingKm'] % 2 == 0 for t in plan['tiles']))
        self.assertIn('dgm1_32_507_5396_2_bw.zip', [t['dgmArchive'] for t in plan['tiles']])


if __name__ == '__main__':
    unittest.main()
