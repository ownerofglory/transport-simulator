# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pyproj", "shapely>=2"]
# ///
"""Extract georeferenced U12 scenery candidates from one cached OSM/LGL tile.

Usage: uv run tools/process-u12-osm-tile.py CACHE EASTING_KM NORTHING_KM OUTPUT.json
Each candidate retains the source OSM ID, UTM coordinates and DGM1 elevation.
This intermediate is not an app asset; model fitting and tile streaming are separate.
"""
import gzip
import importlib.util
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pyproj import Transformer
from shapely import LineString, Point, Polygon, STRtree

spec = importlib.util.spec_from_file_location('u12plan', Path(__file__).with_name('plan-stuttgart-u12-tiles.py'))
planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(planner)


def osm_kind(tags):
    if tags.get('natural') == 'tree': return 'tree'
    if tags.get('highway') == 'traffic_signals': return 'traffic_signal'
    if tags.get('highway') == 'street_lamp': return 'street_lamp'
    if tags.get('highway') == 'bus_stop': return 'bus_stop'
    if tags.get('public_transport') == 'platform' and tags.get('bus') == 'yes': return 'bus_stop'
    if tags.get('amenity') in ('bench', 'waste_basket', 'shelter'): return tags['amenity']
    return None



def signal_placement(point, direction, roads, building_index, rail):
    """Estimate a signal pole from an oriented OSM stop-line node.

    Return None where the mapped way/direction cannot support a safe placement.
    """
    if direction not in ('forward', 'backward') or not roads:
        return None
    nearest = min(roads, key=lambda road: road[0].distance(point))
    line, width = nearest
    if line.distance(point) > 5:
        return None
    d = line.project(point)
    a, b = line.interpolate(max(0, d - 2)), line.interpolate(min(line.length, d + 2))
    if a.distance(b) < 0.1:
        return None
    angle = math.atan2(b.y - a.y, b.x - a.x)
    if direction == 'backward': angle += math.pi
    # OSM nodes are generally on the stop line, so move the pole behind it
    # and towards the right-hand kerb of the mapped direction of travel.
    for back in (2, 4, 6, 8):
        x = point.x - back * math.cos(angle) + (width / 2 + .6) * math.sin(angle)
        y = point.y - back * math.sin(angle) - (width / 2 + .6) * math.cos(angle)
        candidate = Point(x, y)
        if rail.distance(candidate) < 6: continue
        if building_index and building_index.query(candidate, predicate='dwithin', distance=.5).size: continue
        return x, y, angle
    return None


def extract(osm_path, tile_e, tile_n, corridor, project, height, rail=None):
    rail = rail if rail is not None else LineString()
    root = ET.parse(osm_path).getroot()
    nodes = {n.get('id'): project.transform(float(n.get('lon')), float(n.get('lat'))) for n in root.findall('node')}
    results = []
    roads, building_polygons = [], []
    widths = {'primary': 8, 'secondary': 7, 'tertiary': 6.5, 'residential': 5.5, 'unclassified': 5, 'service': 3}
    for way in root.findall('way'):
        tags = {t.get('k'): t.get('v') for t in way.findall('tag')}
        refs = [nd.get('ref') for nd in way.findall('nd')]
        if len(refs) < 2 or any(ref not in nodes for ref in refs): continue
        coords = [nodes[ref] for ref in refs]
        kind = tags.get('highway')
        if kind in widths and tags.get('area') != 'yes':
            try: width = min(16, max(2, float(tags.get('width', widths[kind]))))
            except ValueError: width = widths[kind]
            roads.append((LineString(coords), width, set(refs)))
        if tags.get('building') and len(coords) >= 4 and coords[0] == coords[-1]:
            poly = Polygon(coords)
            if poly.is_valid and not poly.is_empty: building_polygons.append(poly)
    building_index = STRtree(building_polygons) if building_polygons else None
    def add(kind, element, point, extra=None):
        x, y = point
        # Half-open bounds ensure overlapping source requests do not duplicate features.
        if not (tile_e * 1000 <= x < (tile_e + 2) * 1000 and tile_n * 1000 <= y < (tile_n + 2) * 1000): return
        if not corridor.intersects(Point(point)): return
        z = height(x, y)
        if z is None: return
        item = {'id': element.tag + '/' + element.get('id'), 'kind': kind,
                'utm': [round(x, 2), round(y, 2), round(z, 2)]}
        if extra: item.update(extra)
        results.append(item)
    for node in root.findall('node'):
        tags = {t.get('k'): t.get('v') for t in node.findall('tag')}
        kind = osm_kind(tags)
        if kind:
            extra = {'tags': tags}
            point = nodes[node.get('id')]
            if kind == 'traffic_signal':
                incident = [(line, width) for line, width, refs in roads if node.get('id') in refs]
                result = signal_placement(Point(point), tags.get('traffic_signals:direction'), incident, building_index, rail)
                if result:
                    x, y, angle = result
                    z = height(x, y)
                    if z is not None:
                        extra['poleUtm'] = [round(x, 2), round(y, 2), round(z, 2)]
                        extra['roadDirectionRadians'] = round(angle, 5)
            add(kind, node, point, extra)
    for way in root.findall('way'):
        tags = {t.get('k'): t.get('v') for t in way.findall('tag')}
        refs = [nd.get('ref') for nd in way.findall('nd')]
        if any(ref not in nodes for ref in refs): continue
        coords = [nodes[ref] for ref in refs]
        if tags.get('building') and tags['building'] != 'no' and len(coords) >= 4 and coords[0] == coords[-1]:
            poly = Polygon(coords)
            if poly.is_empty or not poly.is_valid or poly.area < 10: continue
            c = poly.representative_point()
            add('building', way, (c.x, c.y), {'outline': [[round(x, 2), round(y, 2)] for x, y in coords], 'tags': tags})
        elif osm_kind(tags) and coords:
            polyline = LineString(coords) if len(coords) > 1 else Point(coords[0])
            c = polyline.centroid
            add(osm_kind(tags), way, (c.x, c.y), {'tags': tags})
    return results


class Elevation:
    def __init__(self, path):
        self.grids = {}
        with ZipFile(path) as archive:
            for name in archive.namelist():
                if not name.endswith('.xyz'): continue
                with archive.open(name) as stream:
                    xyz = np.fromstring(stream.read().decode('ascii'), sep=' ').reshape(-1, 3)
                if len(xyz) != 1_000_000: raise ValueError(f'Unexpected DGM dimensions: {name}')
                xyz = xyz.reshape(1000, 1000, 3)
                west = int(xyz[0, 0, 0] // 1000) * 1000
                south = int(xyz[-1, 0, 1] // 1000) * 1000
                self.grids[(west, south)] = xyz[::-1, :, 2].copy()
    def __call__(self, x, y):
        west, south = int(x // 1000) * 1000, int(y // 1000) * 1000
        grid = self.grids.get((west, south))
        if grid is None: return None
        # XYZ samples represent pixel centres; nearest sample avoids crossing sheet edges.
        i = min(999, max(0, int(x - west)))
        j = min(999, max(0, int(y - south)))
        return float(grid[j, i])


def process(cache, e, n):
    route = max((r for r in json.loads(Path('public/data/routes-stadtbahn.json').read_text())['routes']
                 if r['line'] == 'U12' and r.get('geoPoints')), key=lambda r: r['routeLengthM'])
    project = Transformer.from_crs(4326, 25832, always_xy=True)
    rail = LineString([project.transform(lon, lat) for lat, lon in route['geoPoints']])
    corridor = rail.buffer(170)
    elevation = Elevation(cache / f'dgm1_32_{e}_{n}_2_bw.zip')
    # 10 m terrain grid for a preview; feature elevations retain 1 m sampling.
    grid = [elevation(e * 1000 + min(x, 1999.5), n * 1000 + min(y, 1999.5))
            for y in range(0, 2001, 10) for x in range(0, 2001, 10)]
    if any(v is None for v in grid): raise ValueError('Missing DGM data in terrain grid')
    return {'tile': [e, n], 'crs': 'EPSG:25832', 'heightDatum': 'NHN',
            'routeId': route['id'], 'terrainStepM': 10, 'terrain': [round(z, 2) for z in grid],
            'features': extract(cache / f'osm_{e}_{n}.osm', e, n, corridor, project, elevation, rail)}


if __name__ == '__main__':
    cache, e, n, output = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
    data = process(cache, e, n)
    output.write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False))
    print(output, len(data['features']), 'features')
