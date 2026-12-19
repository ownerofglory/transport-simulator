# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pyproj", "shapely>=2", "mapbox-earcut"]
# ///
"""From the repository root, create a cache directory, then run:
blender -b --factory-startup --disable-autoexec ../stuttgart-assets/Stuttgart.blend \\
  --python-exit-code 1 --python tools/export-stuttgart-models.py -- /tmp/u15data/models.json
uv run tools/import-stuttgart-u15.py /tmp/u15data

For Heumaden–Ruhbank use a separate cache containing models.json and u7-kit.json
(run the same exporter on blender/buildings/u7-building-kit-route.blend), then append u7 to the importer command.
"""
import gzip
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

from stuttgart_models import fit_models
import mapbox_earcut
import numpy as np
from pyproj import Transformer
from shapely import LineString, Point, box, get_parts, line_interpolate_point, get_coordinates

cache = Path(sys.argv[1])
cache.mkdir(parents=True, exist_ok=True)
output = Path("public/data/scenery")
output.mkdir(exist_ok=True)
line_id = sys.argv[2] if len(sys.argv) > 2 else "u15"
if line_id == "u7":
    latitude, longitude = 48.745, 9.215
    bbox = "9.191,48.735,9.238,48.756"
    tiles = [(513, 5398), (515, 5398), (517, 5398), (513, 5400)]
elif line_id == "u15":
    latitude, longitude = 48.77, 9.19
    bbox = "9.183,48.759,9.204,48.781"
    tiles = [(513, 5400), (513, 5402), (515, 5400)]
else:
    raise ValueError(line_id)
x0, y0 = (min(t[i] for t in tiles)*1000 for i in range(2))
east_scale = 111320 * np.cos(np.radians(latitude))
utm = Transformer.from_crs(4326, 25832, always_xy=True)


def source(url):
    path = cache / url.split("/")[-1].split("?")[0]
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    return path


def archives(product):
    folder = "dgm" if product == "dgm1" else "lod2"
    for east, north in tiles:
        name = f"{product}_32_{east}_{north}_2_bw.zip"
        with ZipFile(source(f"https://opengeodata.lgl-bw.de/data/{folder}/{name}")) as archive:
            for name in sorted(archive.namelist()):
                if name.endswith((".xyz", ".gml")):
                    with archive.open(name) as f:
                        yield f


# Local east/north metres in the same geographic projection as the simulator.
def local(lon, lat):
    return [(lon - longitude) * east_scale, (lat - latitude) * 111320]


def grid(east, north):
    return utm.transform(longitude + east / east_scale, latitude + north / 111320)


osm_file = cache / "map.osm"
if not osm_file.exists():
    urllib.request.urlretrieve(f"https://api.openstreetmap.org/api/0.6/map?bbox={bbox}", osm_file)
osm = ET.parse(osm_file)
nodes = {n.get("id"): local(float(n.get("lon")), float(n.get("lat"))) for n in osm.findall("node")}
ways = {int(w.get("id")): w for w in osm.findall("way")}


def points(way):
    return [nodes[n.get("ref")] for n in way.findall("nd")]


def track(ids):
    path = []
    for key in ids:
        segment = points(ways[key])
        if path:
            assert path[-1] == segment[0], key
        path.extend(segment[1:] if path else segment)
    return LineString(path)


if line_id == "u7":
    # Follow the main tracks through Sillenbuch, bypassing the Heumaden sidings.
    up = track([40928219, 231118053, 25675194, 25675195, 231118083, 25674717,
                372485252, 25740684, 231118075, 231118079, 25740687, 231118043])
    down = track([260664666, 231118056, 25740659, 231118068, 231118060, 24468588,
                  372485253, 12815033, 231118064, 13868468, 578443553, 231118050, 37590674])
else:
    # Trace the two running rails through the Olgaeck junction, excluding the U7 branch.
    up = track([229329610, 229759522, 231117974, 316384343, 316384342, 231118034, 316529558, 231118010])
    down = track([231117996, 231118021, 231117992, 231117984, 231118005, 231118001, 231117978,
                  316384338, 316384344, 316384340, 316384341, 673041247, 25250108])
samples = get_coordinates(line_interpolate_point(up, np.arange(0, up.length, 2)))
pairs = []
for p in samples:
    q = down.interpolate(down.project(Point(p)))
    if q.distance(Point(p)) < 14:
        pairs.append((p + q.coords[0]) / 2)
# Include both platforms and the first 100 metres beyond Stelle.
pairs = pairs[-1810:] if line_id == "u7" else pairs[:1950]
center = LineString(pairs)
assert center.length > (3520 if line_id == "u7" else 3750) and np.linalg.norm(np.diff(pairs, axis=0), axis=1).max() < 7


def smooth(a, radius):
    kernel = np.hanning(2 * radius + 1)
    return np.convolve(np.pad(a, radius, mode="edge"), kernel / kernel.sum(), mode="valid")


rail = get_coordinates(line_interpolate_point(center, np.arange(0, center.length, 2)))
east, north = (smooth(axis, 4) for axis in rail.T)
center = LineString(np.c_[east, north])
area = center.buffer(155)
print("Survey extent", center.length, center.bounds)

# DGM1 records are at pixel centres, ordered west to east, then north to south.
dem = np.full((4000, 6000), np.nan, np.float32)
for f in archives("dgm1"):
    xyz = np.fromstring(f.read().decode("ascii"), sep=" ").reshape(1000, 1000, 3)
    x, y = int(xyz[0, 0, 0]) - x0, int(xyz[-1, 0, 1]) - y0
    assert (xyz[-1, -1, :2] - xyz[0, 0, :2] == [999, -999]).all()
    dem[y:y+1000, x:x+1000] = xyz[::-1, :, 2]


def elevation(e, n):
    x, y = grid(e, n)
    x, y = x - x0 - 0.5, y - y0 - 0.5
    i, j = x.astype(int), y.astype(int)
    u, v = x - i, y - j
    return ((1-v) * ((1-u)*dem[j, i] + u*dem[j, i+1]) + v * ((1-u)*dem[j+1, i] + u*dem[j+1, i+1]))


def cm(values):
    assert np.isfinite(values).all()
    return np.rint(np.array(values) * 100).astype(int).tolist()


# Smooth laser-scan noise over a vehicle length before fitting the rail bed.
profile = smooth(elevation(east, north), 32 if line_id == "u7" else 9)
print("Rail length, grade range", center.length, np.min(np.diff(profile)/2), np.max(np.diff(profile)/2))
terrain = []
terrain_area = center.buffer(170)
left, bottom, right, top = np.floor(np.array(terrain_area.bounds)/100).astype(int)
for x in range(left*100, right*100+100, 100):
    for y in range(bottom*100, top*100+100, 100):
        if not terrain_area.intersects(box(x, y, x+100, y+100)):
            continue
        X, Y = np.meshgrid(np.arange(x, x+101, 2), np.arange(y, y+101, 2))
        h = elevation(X, Y)
        terrain.append([x, y, cm(h.ravel())])

widths = dict(primary=8, secondary=7, tertiary=6.5, residential=5.5, unclassified=5,
              living_street=4, service=3, primary_link=4, secondary_link=4, tertiary_link=4)
paths = dict(footway=1.9, pedestrian=3.5, cycleway=2, path=1.5, steps=1.8)
roads, footways = [], []
road_area = center.buffer(145)
for way in ways.values():
    tags = {t.get("k"): t.get("v") for t in way.findall("tag")}
    kind = tags.get("highway")
    width = widths.get(kind, paths.get(kind))
    if not width or any(tags.get(k, "no") != "no" for k in ("bridge", "tunnel", "area")):
        continue
    if tags.get("oneway") == "yes" and tags.get("lanes", "1") == "1":
        width = min(width, 3.6)
    if tags.get("width", "").replace(".", "", 1).isdigit():
        width = min(16, max(2, float(tags["width"])))
    for line in get_parts(LineString(points(way)).intersection(road_area)):
        if line.length > 1:
            target = footways if kind in paths else roads
            target.append([width, cm(get_coordinates(line.segmentize(2)))])
            if kind in paths:
                continue
            # A sidewalk tagged on the carriageway has no independent way.
            # Leave "separate" paths to their own mapped geometry.
            for side, sign in [("left", 1), ("right", -1)]:
                sidewalk = tags.get("sidewalk:" + side, tags.get("sidewalk:both", tags.get("sidewalk")))
                if sidewalk not in ("yes", "both", side):
                    continue
                edge = line.offset_curve(sign * (width / 2 + 1.15))
                for part in get_parts(edge):
                    if part.length > 1:
                        footways.append([2.4, cm(get_coordinates(part.segmentize(2)))])

# Triangulate in each surface's own plane, including inner courtyard rings.
def triangles(polygon):
    rings = [np.fromstring(p.text, sep=" ").reshape(-1, 3)[:-1] for p in polygon.findall(".//{*}posList")]
    vertices = np.concatenate(rings)
    ring = rings[0] - rings[0][0]
    normal = np.cross(ring, np.roll(ring, 1, axis=0)).sum(axis=0)
    projected = np.delete(vertices, np.argmax(abs(normal)), axis=1)
    ends = np.cumsum([len(r) for r in rings], dtype=np.uint32)
    indices = mapbox_earcut.triangulate_float64(projected, ends)
    # Earcut flattens each face. Restore the original outward CityGML winding
    # so the façade modules consistently project onto the street side.
    if len(indices):
        a, b, c = vertices[indices[:3]]
        if np.dot(np.cross(b-a, c-a), normal) > 0:
            indices = indices.reshape(-1, 3)[:, ::-1].ravel()
    lon, lat = utm.transform(*vertices[:, :2].T, direction="INVERSE")
    return np.c_[*local(lon, lat), vertices[:, 2]][indices]


buildings = []
for f in archives("LoD2"):
    for _, member in ET.iterparse(f):
        if not member.tag.endswith("}cityObjectMember"):
            continue
        anchor = member.find(".//{*}GroundSurface//{*}posList")
        if anchor is not None:
            x, y = map(float, anchor.text.split()[:2])
            p = Point(local(*utm.transform(x, y, direction="INVERSE")))
            if area.contains(p):
                walls, roofs = [], []
                for name, target in [("WallSurface", walls), ("RoofSurface", roofs)]:
                    for polygon in member.findall(f".//{{*}}{name}//{{*}}Polygon"):
                        face = triangles(polygon)
                        if len(face):
                            target.append(cm(face))
                if walls and roofs:
                    buildings.append([walls, roofs])
        member.clear()

print("Terrain blocks, roads, footways, buildings", len(terrain), len(roads), len(footways), len(buildings))
assert len(buildings) > 400 and len(roads) > 100
data = dict(origin=[latitude, longitude], rail=cm(np.c_[east, north, profile]), terrain=terrain,
                buildings=buildings, roads=roads, footways=footways)
if line_id == "u7":
    # Both directions share a centreline. Average the two mapped portal locations.
    bore = points(ways[372485252])
    reverse = points(ways[24468588])[::-1]
    portals = [round(center.project(Point(np.mean([bore[i], reverse[i]], axis=0))) / 2) for i in (0, -1)]
    print("Tunnel sample indices", portals)
    data["tunnels"] = [portals]
models = json.loads((cache / "models.json").read_text())
if line_id == "u7":
    models.update(json.loads((cache / "u7-kit.json").read_text()))
fit_models(data, models, osm, nodes, center)
if line_id == "u7":
    data["stations"] = {"Schemppstraße": json.loads((output / "schemppstrasse.json").read_text())}
with (output / f"{line_id}.json.gz").open("wb") as stream, gzip.GzipFile(fileobj=stream, mode="wb", mtime=0) as f:
    f.write(json.dumps(data, separators=(",", ":")).encode())
