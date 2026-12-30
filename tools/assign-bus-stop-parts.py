"""Choose the parts of each bus stop from its OpenStreetMap attributes.

python3 tools/assign-bus-stop-parts.py --routes public/data/routes-bus.json --out public/data/bus-stops.json \
    --route 42-0-0-42-1-T2-10-j26 --osm .cache/bus-stops-osm.json

The OSM extracts are downloaded once and then reused; delete them to refresh or to add routes. Without --route every line is covered.
OSM says whether a stop has a shelter but not what it looks like, so the shelter kind is a rule based on how
densely stops are packed around it. Everything a stop does not get from OSM is listed in the printed report.
"""
import argparse
import bisect
import collections
import json
import math
import re
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

ENDPOINT = 'https://overpass-api.de/api/interpreter'
MATCH_M = 25
CELL = .005
# Stops, counted per direction, within a kilometre.
CITY_STOPS, TOWN_STOPS = 32, 14
# The app's kerb runs this far beside the route line, and its paving is this deep.
KERB_OFFSET_M, PAVING_M, PLATFORM_HALF_M = 3.1, 4.1, 10
KEYS = ('shelter', 'bench', 'bin', 'lit', 'tactile_paving')


def metres(a, b):
    return math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0])))


def fetch(query, path=None):
    request = urllib.request.Request(ENDPOINT, urllib.parse.urlencode({'data': query}).encode(), {'User-Agent': 'transit-scenery-tool/1.0'})
    answer = urllib.request.urlopen(request, timeout=150).read()
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(answer)
    return json.loads(answer)


def download(poles, path):
    lats, lons = [p[0] for p in poles], [p[1] for p in poles]
    box = f'({min(lats) - .01:.3f},{min(lons) - .01:.3f},{max(lats) + .01:.3f},{max(lons) + .01:.3f})'
    query = f'''[out:json][timeout:120];(node["highway"="bus_stop"]{box};nwr["public_transport"="platform"]{box};);out tags center;'''
    fetch(query, path)


class Line:
    """The route as the app draws it, sampled by the distances of its stations.

    The app projects houses from the first shape point, while the control points were scaled on import.
    """

    def __init__(self, route):
        self.origin, self.length = route['geoPoints'][0], route['routeLengthM']
        self.points = [(-x, z) for x, _, z in route['controlPoints']]
        self.distances = [0]
        for a, b in zip(self.points, self.points[1:]):
            self.distances.append(self.distances[-1] + math.dist(a, b))

    def project(self, point):
        scale = 111320 * math.cos(math.radians(self.origin[0]))
        return (point[1] - self.origin[1]) * scale, (point[0] - self.origin[0]) * 111320

    def geo(self, point):
        return self.origin[0] + point[1] / 111320, self.origin[1] + point[0] / 111320 / math.cos(math.radians(self.origin[0]))

    def at(self, distance, side=0.):
        distance = min(max(distance * self.distances[-1] / self.length, 0), self.distances[-1])
        i = min(max(bisect.bisect_right(self.distances, distance) - 1, 0), len(self.points) - 2)
        a, b, run = self.points[i], self.points[i + 1], (self.distances[i + 1] - self.distances[i]) or 1
        dx, dy = (b[0] - a[0]) / run, (b[1] - a[1]) / run
        ahead = distance - self.distances[i]
        return a[0] + dx * ahead + dy * side, a[1] + dy * ahead - dx * side


def inside(point, ring):
    x, y = point
    hit = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def measure_room(routes, path):
    """Free depth behind the kerb, for the stops where a house stands on the paving."""
    lines = [(Line(route), route['stations']) for route in routes]
    if not path.exists():
        spots = sorted({tuple(round(v, 4) for v in line.geo(line.at(s['distanceM']))) for line, stations in lines for s in stations})
        found = {}
        for i in range(0, len(spots), 150):
            ways = ''.join(f'wr["building"](around:30,{lat},{lon});' for lat, lon in spots[i:i + 150])
            for way in fetch(f'[out:json][timeout:120];({ways});out geom;')['elements']:
                for part in way.get('members', [way]):
                    if part.get('role', 'outer') == 'outer' and part.get('geometry'):
                        found[part.get('ref', way['id'])] = [(g['lat'], g['lon']) for g in part['geometry']]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(list(found.values())))
    grid = collections.defaultdict(list)
    for ring in json.loads(path.read_text()):
        for cell in {(int(lat / CELL), int(lon / CELL)) for lat, lon in ring}:
            grid[cell].append(ring)
    room = {}
    for line, stations in lines:
        for station in stations:
            lat, lon = line.geo(line.at(station['distanceM']))
            row, column = int(lat / CELL), int(lon / CELL)
            houses = [[line.project(p) for p in ring] for i in (-1, 0, 1) for j in (-1, 0, 1) for ring in grid.get((row + i, column + j), ())]
            free = PAVING_M
            for along in range(-PLATFORM_HALF_M, PLATFORM_HALF_M + 1):
                depth = 0.
                while depth < free:
                    spot = line.at(station['distanceM'] + along, KERB_OFFSET_M + depth)
                    if any(inside(spot, ring) for ring in houses):
                        free = depth
                    depth += .2
            if free < PAVING_M and 'lat' in station:
                key = f"{station['lat']:.5f},{station['lon']:.5f}"
                room[key] = round(min(free, room.get(key, PAVING_M)), 1)
    return room


def words(name):
    return {w[:5] for w in re.findall(r'\w+', name.lower().replace('straße', 'str')) if len(w) > 2}


def load_osm(path):
    grid = collections.defaultdict(list)
    for element in json.loads(path.read_text())['elements']:
        tags = element.get('tags', {})
        if tags.get('highway') != 'bus_stop' and tags.get('public_transport') != 'platform':
            continue
        point = element.get('center', element)
        point = (point['lat'], point['lon'])
        grid[int(point[0] / CELL), int(point[1] / CELL)].append((point, tags))
    return grid


def around(grid, point, radius):
    reach = math.ceil(radius / (CELL * 111320 * .6))
    row, column = int(point[0] / CELL), int(point[1] / CELL)
    found = [(metres(point, p), tags) for i in range(-reach, reach + 1) for j in range(-reach, reach + 1)
             for p, tags in grid.get((row + i, column + j), ())]
    return sorted((x for x in found if x[0] <= radius), key=lambda x: x[0])


def attributes(grid, point, name):
    """Tags of the nearest matching stop, completed by the others of the same name close by."""
    close = around(grid, point, MATCH_M)
    same = [x for x in close if words(x[1].get('name', '')) & words(name)] or close
    merged = {}
    # The opposite stop is often within reach too, so the nearest one that is described always wins.
    for _, tags in sorted(same, key=lambda x: 'shelter' not in x[1]):
        merged = {**tags, **merged}
    return merged


def design(tags, density, point):
    yes = lambda key: tags.get(key) not in (None, 'no', 'none')
    city, town = density >= CITY_STOPS, density >= TOWN_STOPS
    seed = zlib.crc32(f'{point[0]:.5f},{point[1]:.5f}'.encode())
    guessed = [key for key in KEYS if key not in tags]
    parts = {}
    # A porch is a roof belonging to the building behind, which the scenery draws.
    if yes('shelter') and tags.get('shelter_type') != 'porch':
        parts['shelter'] = 'glass' if city else ('glass', 'arch')[seed % 2] if town else ('timber', 'solid', 'arch')[seed % 3]
    if yes('bench'):
        parts['bench'] = True
    if yes('bin') or 'bin' not in tags:
        parts['bin'] = True
    if yes('passenger_information_display') or 'realtime' in tags.get('departures_board', ''):
        parts['display'] = True
    if tags.get('kerb') == 'raised' or 'kerb' not in tags and (yes('tactile_paving') or tags.get('wheelchair') == 'yes'):
        parts['raised'] = True
    if 'kerb' not in tags:
        guessed.append('kerb')
    if yes('tactile_paving'):
        parts['tactile'] = True
    if yes('lit'):
        parts['lamp'] = True
    if city and parts.get('shelter') and yes('lit'):
        parts['advert'] = True
    return parts, guessed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--routes', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--osm', type=Path, default=Path('.cache/bus-stops-osm.json'))
    parser.add_argument('--buildings', type=Path, default=Path('.cache/bus-stops-buildings.json'))
    parser.add_argument('--route', action='append', help='route id; repeat for several, leave out for all')
    args = parser.parse_args()

    routes = json.loads(args.routes.read_text())['routes']
    unknown = set(args.route or ()) - {r['id'] for r in routes}
    if unknown:
        parser.error(f'unknown routes: {sorted(unknown)}')
    routes = [r for r in routes if not args.route or r['id'] in args.route]
    poles = {(s['lat'], s['lon']): s['name'] for r in routes for s in r['stations'] if 'lat' in s}
    if not args.osm.exists():
        download(poles, args.osm)
    grid = load_osm(args.osm)

    designs, stops, guesses, shelters, unmatched = [], {}, collections.Counter(), collections.Counter(), []
    for point, name in sorted(poles.items()):
        tags = attributes(grid, point, name)
        if not tags:
            unmatched.append(name)
        parts, guessed = design(tags, len(around(grid, point, 1000)), point)
        guesses.update(guessed)
        shelters[parts.get('shelter')] += 1
        if parts not in designs:
            designs.append(parts)
        stops[f'{point[0]:.5f},{point[1]:.5f}'] = designs.index(parts)
    room = measure_room(routes, args.buildings)
    args.out.write_text(json.dumps({
        'attribution': 'Stop equipment © OpenStreetMap contributors (ODbL)', 'designs': designs, 'stops': stops, 'room': room
    }, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'{len(stops)} stops, {len(designs)} designs, shelters {dict(shelters)}')
    print('houses on the paving, metres left:', {poles[p]: room[k] for p in poles for k in [f'{p[0]:.5f},{p[1]:.5f}'] if k in room})
    print('not in OSM:', unmatched)
    print('without the tag:', dict(guesses))


if __name__ == '__main__':
    main()
