# /// script
# requires-python = ">=3.11"
# dependencies = ["shapely>=2"]
# ///
"""Summarize deduplicated building footprints in processed U12 tile JSON files."""
import collections
import json
import math
import statistics
import sys
from pathlib import Path
from shapely import Polygon

seen = set()
groups = collections.defaultdict(list)
for path in map(Path, sys.argv[1:]):
    for feature in json.loads(path.read_text())['features']:
        if feature.get('kind') != 'building' or feature['id'] in seen:
            continue
        seen.add(feature['id'])
        polygon = Polygon(feature['outline'])
        rectangle = polygon.minimum_rotated_rectangle
        if polygon.is_empty or not polygon.is_valid or rectangle.area < 25:
            continue
        corners = list(rectangle.exterior.coords)
        sides = [math.dist(a, b) for a, b in zip(corners, corners[1:])]
        width, depth = max(sides), min(sides)
        if depth < 3:
            continue
        rectangular = polygon.area / rectangle.area > .85
        kind = ('compact rectangular' if width < 18 and depth < 15 and rectangular else
                'elongated rectangular' if width >= 18 and width / depth > 1.6 and rectangular else
                'large irregular' if width >= 18 else 'compact irregular')
        groups[kind].append((width, depth))
print('Unique mapped buildings:', len(seen))
for kind, values in sorted(groups.items(), key=lambda item: -len(item[1])):
    print(f'{kind}: {len(values)}, median {statistics.median(v[0] for v in values):.1f} x {statistics.median(v[1] for v in values):.1f} m')
