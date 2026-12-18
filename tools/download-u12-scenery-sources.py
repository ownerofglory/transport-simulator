# /// script
# requires-python = ">=3.11"
# dependencies = ["pyproj", "shapely>=2"]
# ///
"""Download U12 LGL DGM/LoD2 and OSM source tiles into a disposable cache.

Usage: uv run tools/download-u12-scenery-sources.py /path/to/cache
Data is for offline import; it is not a ready-to-load scenery layer.
"""
import importlib.util
import json
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from pyproj import Transformer

spec = importlib.util.spec_from_file_location('u12plan', Path(__file__).with_name('plan-stuttgart-u12-tiles.py'))
planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(planner)
cache = Path(sys.argv[1])
cache.mkdir(parents=True, exist_ok=True)
plan = planner.plan('public/data/routes-stadtbahn.json')
project = Transformer.from_crs(25832, 4326, always_xy=True)


def fetch(url, destination, archive=False):
    if destination.exists() and destination.stat().st_size:
        if not archive or zipfile.is_zipfile(destination):
            return
    temp = destination.with_suffix(destination.suffix + '.part')
    request = urllib.request.Request(url, headers={'User-Agent': 'StuttgartTransitSimulator scenery offline import (non-commercial)'})
    try:
        with urllib.request.urlopen(request, timeout=90) as response, temp.open('wb') as out:
            while block := response.read(1024 * 1024):
                out.write(block)
        if archive and not zipfile.is_zipfile(temp):
            raise ValueError(f'Invalid zip: {url}')
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)


for tile in plan['tiles']:
    e, n = tile['eastingKm'], tile['northingKm']
    for key, folder in [('dgmArchive', 'dgm'), ('lodArchive', 'lod2')]:
        name = tile[key]
        print('download', name, flush=True)
        fetch(f'https://opengeodata.lgl-bw.de/data/{folder}/{name}', cache / name, archive=True)
    # Four one-kilometre requests keep dense city-centre responses below the
    # OSM map API node limit. Deduplicate overlapping objects by type and ID.
    output = cache / f'osm_{e}_{n}.osm'
    if not output.exists():
        merged = ET.Element('osm', version='0.6')
        seen = set()
        for dx in (0, 1):
            for dy in (0, 1):
                x, y = (e + dx) * 1000, (n + dy) * 1000
                corners = [project.transform(a, b) for a in (x - 20, x + 1020)
                           for b in (y - 20, y + 1020)]
                bbox = ','.join(str(round(v, 7)) for v in (min(p[0] for p in corners), min(p[1] for p in corners),
                                                            max(p[0] for p in corners), max(p[1] for p in corners)))
                part = cache / f'osm_{e}_{n}_{dx}_{dy}.osm'
                print('download OSM', e, n, dx, dy, flush=True)
                fetch(f'https://api.openstreetmap.org/api/0.6/map?bbox={bbox}', part)
                for item in ET.parse(part).getroot():
                    key = (item.tag, item.get('id'))
                    if key not in seen:
                        seen.add(key)
                        merged.append(item)
                time.sleep(1)
        ET.ElementTree(merged).write(output, encoding='utf-8', xml_declaration=True)
(cache / 'tile-plan.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False))
