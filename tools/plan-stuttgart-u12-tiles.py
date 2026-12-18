# /// script
# requires-python = ">=3.11"
# dependencies = ["pyproj", "shapely>=2"]
# ///
"""Plan the official LGL 2 km tiles intersecting the U12 corridor.

Usage: uv run tools/plan-stuttgart-u12-tiles.py [route-package.json]

The output is a planning manifest, not scenery or proof of above-ground track.
Tile names follow the LGL archive origin grid (odd east, even north, in km).
"""
import json
import sys
from pathlib import Path

from pyproj import Transformer
from shapely import LineString, box


def lgl_tile_origins(points, radius=170):
    """Return 2 km LGL archive origins touched by a metric corridor."""
    corridor = LineString(points).buffer(radius)
    xmin, ymin, xmax, ymax = corridor.bounds
    # LGL's Baden-Württemberg 2 km sheets start at odd easting kilometres.
    e0 = (int(xmin // 1000) - 1) // 2 * 2 + 1
    e1 = (int(xmax // 1000) - 1) // 2 * 2 + 1
    n0 = int(ymin // 2000) * 2
    n1 = int(ymax // 2000) * 2
    return [(e, n) for e in range(e0, e1 + 1, 2)
            for n in range(n0, n1 + 1, 2)
            if corridor.intersects(box(e * 1000, n * 1000, (e + 2) * 1000, (n + 2) * 1000))]


def plan(path):
    feed = json.loads(Path(path).read_text())
    candidates = [r for r in feed['routes'] if r['line'] == 'U12' and r.get('geoPoints')]
    if not candidates:
        raise ValueError('No U12 route with geographic coordinates')
    route = max(candidates, key=lambda r: r['routeLengthM'])
    projection = Transformer.from_crs(4326, 25832, always_xy=True)
    points = [projection.transform(lon, lat) for lat, lon in route['geoPoints']]
    tiles = lgl_tile_origins(points)
    return {
        'routeId': route['id'], 'routeLengthM': route['routeLengthM'],
        'source': feed['attribution'], 'crs': 'EPSG:25832', 'corridorRadiusM': 170,
        'status': 'planning only: portal locations and source availability require verification',
        'tiles': [{'eastingKm': e, 'northingKm': n,
                   'dgmArchive': f'dgm1_32_{e}_{n}_2_bw.zip',
                   'lodArchive': f'LoD2_32_{e}_{n}_2_bw.zip'} for e, n in tiles],
    }


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else 'public/data/routes-stadtbahn.json'
    print(json.dumps(plan(path), indent=2, ensure_ascii=False))
