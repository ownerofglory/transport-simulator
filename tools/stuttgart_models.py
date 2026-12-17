"""Fit reusable Blender assets to a Stuttgart survey in local east/north metres."""
import math

import numpy as np
from shapely import LineString, MultiPoint, Point, Polygon, STRtree, get_coordinates


def fit_models(data, models, osm, nodes, center):
    # Each placement stores east/north cm, yaw in radians, scale and optionally
    # a LoD2 index. Mesh +Z is the front. World +X points west, +Z north.
    data["facades"] = {k[3:]: v for k, v in models.items() if k.startswith("bay")}
    if "heumaden" in models:
        data["shopfronts"] = []
    placed = {key: [] for key in models if not key.startswith("bay")}
    outlines = []
    for index, (walls, roofs) in enumerate(data["buildings"]):
        vertices = np.concatenate(walls) / 100
        roof = np.concatenate(roofs) / 100
        footprint = MultiPoint(vertices[:, :2]).convex_hull
        outlines.append(footprint)
        # Survey guide: shops cluster along Kirchheimer Straße and at Bockelstraße.
        if "shopfronts" in data:
            distance = center.project(footprint.centroid)
            commercial = (1300 <= distance <= 2110 or 2930 <= distance <= 3100) and center.distance(footprint) < 48
            if commercial and footprint.area >= 110:
                data["shopfronts"].append(index)
        if footprint.area < 52 or center.distance(footprint) > 85 or center.distance(footprint) < 10:
            continue
        rect = footprint.minimum_rotated_rectangle
        if footprint.area < rect.area * 0.9:
            continue
        edges = np.diff(get_coordinates(rect), axis=0)
        axis = max(edges, key=np.linalg.norm)
        width = np.linalg.norm(axis)
        axis /= width
        depth = rect.area / width
        height = roof[:, 2].max() - vertices[:, 2].min()
        pitched = np.ptp(roof[:, 2]) > 1.25
        choices = ("gabled", "villa", "white") if pitched else ("mixed", "apartments", "flat")
        if "heumaden" in models:
            # Heumaden terraces present their short elevations to the railway.
            if pitched and distance > 2900 and 5.8 < depth < 7.5 and 9 < width < 13:
                axis = np.array([-axis[1], axis[0]])
                width, depth = depth, width
                choices = ("terrace" if index % 2 else "rowHouse",)
            elif pitched:
                house = "silberwald" if distance < 1550 and index % 3 else "heumaden"
                choices = (house, *choices)
            else:
                choices = ("sillenbuch", "apartments", "flat") if commercial else ("apartments", "flat")
        def scales(key):
            return np.array([width, height, depth]) / models[key]["size"]
        model = min(choices, key=lambda key: np.max(np.abs(scales(key) - 1)))
        scale = scales(model)
        if min(scale) < 0.73 or max(scale) > 1.32:
            continue
        # Reject L-shaped blocks, internal courtyards and groups of separate wings.
        area = sum(abs(np.linalg.det(face[1:, :2] - face[0, :2])) / 2 for face in roof.reshape(-1, 3, 3))
        if not 0.88 < area / rect.area < 1.06:
            continue
        x, y = rect.centroid.coords[0]
        closest = center.interpolate(center.project(rect.centroid))
        if (closest.x-x)*axis[1] - (closest.y-y)*axis[0] < 0:
            axis *= -1
        yaw = math.atan2(-axis[1], -axis[0])
        placed[model].append([round(x*100), round(y*100), round(yaw, 5), *scale.round(4).tolist(), index])

    buildings = STRtree(outlines)
    roads = [(w, LineString(np.array(line)/100)) for w, line in data["roads"]]
    streets = STRtree([line for _, line in roads])
    lanes = STRtree([line.buffer(width/2) for width, line in roads])
    trees = []
    signals = []

    def obstructed(p, margin):
        return (buildings.query(p, predicate="dwithin", distance=margin).size or
                lanes.query(p, predicate="dwithin", distance=margin).size)

    def put(key, p, yaw, scale=1):
        placed[key].append([round(p.x*100), round(p.y*100), round(yaw, 4), *([round(scale, 3)]*3)])

    def plant(p, seed, conifer=False):
        if center.distance(p) < 6 or obstructed(p, 0.75):
            return
        key = "pine" if conifer else ("slender", "summer", "streetTree")[seed % 3]
        put(key, p, seed % 628 / 100, 1.05 + seed % 67 / 100)
        trees.append(p)

    for node in osm.findall("node"):
        tags = {t.get("k"): t.get("v") for t in node.findall("tag")}
        if not tags:
            continue
        p = Point(nodes[node.get("id")])
        if center.distance(p) > 125:
            continue
        seed = int(node.get("id"))
        if tags.get("natural") == "tree":
            plant(p, seed, tags.get("leaf_type") == "needleleaved")
            continue
        kind = {"traffic_signals": "signal", "street_lamp": "lamp"}.get(tags.get("highway"))
        kind = kind or {"bench": "bench", "waste_basket": "bin"}.get(tags.get("amenity"))
        if not kind:
            continue
        width, line = roads[streets.nearest(p)]
        d = line.project(p)
        a, b = line.interpolate(max(0, d-2)), line.interpolate(d+2)
        angle = math.atan2(b.y-a.y, b.x-a.x)
        if kind == "signal":
            # Signal nodes normally denote the stop line on the carriageway.
            # Walk back along the approach and move the mast onto the curb.
            if tags.get("traffic_signals:direction") == "backward":
                angle += math.pi
            for back in (2, 4, 6, 8):
                for side in (1, -1):
                    offset = side * (width/2 + 0.6)
                    q = Point(p.x - back*math.cos(angle) + offset*math.sin(angle),
                              p.y - back*math.sin(angle) - offset*math.cos(angle))
                    if center.distance(q) > 5 and not obstructed(q, 0.15) and all(q.distance(s) > 3 for s in signals):
                        signals.append(q)
                        put(kind, q, angle + math.pi/2)
                        break
                else:
                    continue
                break
        elif center.distance(p) > 6 and not obstructed(p, 0.2):
            put(kind, p, angle + math.pi/2 if kind == "bench" else angle)

    # Fill mapped woodland with repeatable variation where individual trunks are absent.
    corridor = center.buffer(120)
    existing = STRtree(trees)
    ways = {w.get("id"): w for w in osm.findall("way")}

    def woodland(feature):
        return any((t.get("k"), t.get("v")) in (("natural", "wood"), ("landuse", "forest"))
                   for t in feature.findall("tag"))

    def polygon(way):
        ring = [nodes[n.get("ref")] for n in way.findall("nd")]
        return Polygon(ring).buffer(0) if len(ring) >= 4 and ring[0] == ring[-1] else Polygon()

    woods = {key: polygon(w) for key, w in ways.items() if woodland(w)}
    for relation in filter(woodland, osm.findall("relation")):
        members = [(m.get("ref"), m.get("role")) for m in relation.findall("member") if m.get("ref") in ways]
        for key, role in members:
            if role == "outer":
                boundary = polygon(ways[key])
                for inner, kind in members:
                    if kind == "inner":
                        boundary = boundary.difference(polygon(ways[inner]))
                woods[key] = boundary
    for key, boundary in woods.items():
        wood = boundary.intersection(corridor)
        if wood.is_empty:
            continue
        rng = np.random.default_rng(int(key))
        x0, y0, x1, y1 = wood.bounds
        for x in np.arange(x0, x1, 7):
            for y in np.arange(y0, y1, 7):
                p = Point(x + rng.uniform(-2, 2), y + rng.uniform(-2, 2))
                if wood.contains(p) and not existing.query(p, predicate="dwithin", distance=4).size:
                    plant(p, int(rng.integers(100000)), rng.random() < 0.35)

    # Retain the avenue treatment on unmapped stretches, with room for
    # mapped trees, footpaths, facades and the overhead line supports.
    walks = STRtree([LineString(np.array(line)/100) for _, line in data["footways"]])
    existing = STRtree(trees)
    for d in range(75, int(center.length)-75, 15):
        p = center.interpolate(d)
        q = center.interpolate(d+1)
        for side in (-1, 1):
            seed = (d*193 + side*73) % 797
            offset = side * (9 + seed % 7)
            site = Point(p.x + offset*(q.y-p.y), p.y - offset*(q.x-p.x))
            if existing.query(site, predicate="dwithin", distance=7).size:
                continue
            if walks.query(site, predicate="dwithin", distance=1.5).size or obstructed(site, 2):
                continue
            plant(site, seed)

    print("Blender placements", {k: len(v) for k, v in placed.items()})
    data["models"] = {k: dict(models[k], placements=v) for k, v in placed.items() if v}
