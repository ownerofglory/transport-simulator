import importlib.util
import tempfile
import unittest
from pathlib import Path
from shapely import LineString, Point, Polygon, STRtree

spec = importlib.util.spec_from_file_location('u12osm', Path(__file__).with_name('process-u12-osm-tile.py'))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Identity:
    def transform(self, x, y): return x, y


class TileFeaturesTest(unittest.TestCase):
    def test_feature_types_and_half_open_tile_ownership(self):
        osm = '''<osm><node id="1" lon="100" lat="100"><tag k="natural" v="tree"/></node>
        <node id="2" lon="2000" lat="100"><tag k="highway" v="traffic_signals"/></node>
        <node id="3" lon="120" lat="100"/><node id="4" lon="130" lat="100"/>
        <node id="5" lon="130" lat="110"/><node id="6" lon="120" lat="110"/>
        <way id="7"><nd ref="3"/><nd ref="4"/><nd ref="5"/><nd ref="6"/><nd ref="3"/><tag k="building" v="yes"/></way></osm>'''
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'tile.osm'; path.write_text(osm)
            result = mod.extract(path, 0, 0, LineString([(0, 100), (2100, 100)]).buffer(50), Identity(), lambda x, y: 212.25)
        self.assertEqual({x['id'] for x in result}, {'node/1', 'way/7'})
        self.assertTrue(all(x['utm'][2] == 212.25 for x in result))
        self.assertEqual(next(x for x in result if x['kind'] == 'building')['tags']['building'], 'yes')

    def test_signal_placement_uses_direction_and_rejects_building_collision(self):
        roads = [(LineString([(0, 0), (100, 0)]), 6)]
        rail = LineString([(0, 30), (100, 30)])
        placed = mod.signal_placement(Point(50, 0), 'forward', roads, None, rail)
        self.assertAlmostEqual(placed[0], 48)
        self.assertAlmostEqual(placed[1], -3.6)
        self.assertIsNone(mod.signal_placement(Point(50, 0), 'unknown', roads, None, rail))
        blocked = STRtree([Polygon([(35, -5), (51, -5), (51, -2), (35, -2)])])
        self.assertIsNone(mod.signal_placement(Point(50, 0), 'forward', roads, blocked, rail))

    def test_selects_bus_platform_and_rejects_unrelated_nodes(self):
        self.assertEqual(mod.osm_kind({'public_transport': 'platform', 'bus': 'yes'}), 'bus_stop')
        self.assertIsNone(mod.osm_kind({'public_transport': 'platform', 'tram': 'yes'}))
        self.assertEqual(mod.osm_kind({'highway': 'traffic_signals'}), 'traffic_signal')


if __name__ == '__main__': unittest.main()
