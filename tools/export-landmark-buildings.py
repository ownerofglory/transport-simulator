"""Export the landmark buildings to compressed scenery models.

Run: blender -b --python tools/export-landmark-buildings.py [-- name …]
"""
import bpy
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# File, model key -> (collection name starts, origin in Blender metres, lift, slope east and north). Blocks of a
# sloping site stand at different heights, so each origin is the point whose ground height suits its block.
FILES = {
    'fernsehturm': {'fernsehturm': ('0', (0, 0))},
    'milaneo': {'milaneoEast': ('East', (90, -20)), 'milaneoCentre': ('Centre', (0, 0)), 'milaneoWest': ('West', (-90, 0))},
    # The terrain data bulges inside the stadium. The lift keeps the pitch above it.
    'mhparena': {'mhpArena': (('Pitch', 'Stands', 'Roof', 'Rings'), (0, 0), .75)},
    'mercedes-museum': {'mercedesMuseum': (('Glass', 'Ribbons', 'Roof', 'Forecourt'), (0, 0))},
    'gaisburg-gasometer': {'gaisburgGasometer': (('Shell', 'Walkways', 'Roof', 'Lift shaft'), (0, 0))},
    # The blocks already follow the slope; the lift is the model's zero level (225 m) above the ground at its origin.
    'muenster-power-station': {'muensterPowerStation': (
        ('Chimney', 'Boiler houses', 'Turquoise blocks', 'Low buildings', 'Black stacks', 'New plant'), (60, 150), -7.46)},
    'porsche-museum': {
        'porscheMuseum': (('Museum body', 'Cores', 'Entrance level'), (0, 0)), 'porscheSculpture': ('Sculpture', (-10, 65))},
    # Absolute heights again: 248 m for the palace and 220 m for the Wilhelma, minus the ground at each origin.
    'schloss-rosenstein': {'schlossRosenstein': (('Main building', 'Porticoes', 'Middle block', 'Roofs'), (74, -275), .66)},
    'wilhelma': {
        'wilhelmaTheatre': ('Theatre', (322, 262), -.60), 'wilhelmaEntrance': ('Entrance pavilion', (222.6, 128.3), -1.22),
        'wilhelmaWall': ('Terracotta wall', (250, 160.85), -1.35), 'wilhelmaGreenhouses': ('Greenhouses', (134, 212), -2.64),
        'moorishCountryHouse': ('Moorish country house', (6, 400), -10.08), 'damasceneHall': ('Damascene hall', (222, 315), -5.52),
        'wilhelmaBelvedere': ('Belvedere', (-60.3, 429.4), -18.86),
    },
    # Origins are the landmark positions in src/landmarks.ts; the ground there is 249.22, 250.29 and 256.87 m.
    'neues-schloss': {'neuesSchloss': (('Façades', 'Roofs', 'Figures', 'Centre', 'City pavilions'), (109.1, 73.2), -.62)},
    'altes-schloss': {'altesSchloss': (
        ('Dürnitz', 'Terrace', 'Wings', 'Courtyard', 'Round towers', 'Copper domes'), (-16.84, -53.45), .71)},
    'stiftskirche': {'stiftskirche': (
        ('Nave', 'Apostle porch', 'Choir', 'North chapel', 'West tower', 'South tower'), (-152.67, -90.73), -.07)},
    'johanneskirche': {'johanneskirche': (('Nave', 'Side blocks', 'Roofs', 'Choir', 'Entrance front', 'Tower'), (0, 0))},
    # The model stands on 394.9 m, 0.7 m above the terrain data at its origin.
    'grabkapelle': {'grabkapelle': (('Rotunda', 'Dome', 'Porticoes', 'Hilltop', 'Stairs'), (0, 0), .7)},
    'weissenhof': {'weissenhof': (
        ('Mies block', 'Oud terrace', 'Le Corbusier', 'Citrohan', 'Stam', 'Frank', 'Behrens', 'Scharoun', 'Bourgeois', 'Schneck'), (0, 0))},
    # Set to the ground the app draws, which follows the lower track beside the last three.
    'dreifaltigkeit-rot': {
        'dreifaltigkeitRot': (('Nave', 'Aisle and entrance', 'Bell tower', 'Parish rooms',), (0, 8), 0.44),
    },
    'zueblin-haus': {
        'zueblinHaus': (('East wing', 'West wing', 'Glass hall', 'Forecourt',), (10, 0), -1.75),
    },
    'romeo-und-julia': {
        'julia': (('Julia low', 'Julia middle', 'Julia high', 'Julia stairs', 'Julia attics',), (8, -12), -1.2),
        'romeo': (('Romeo tower', 'Romeo shops', 'Romeo annex', 'Romeo garages', 'Romeo attics',), (91, 20), -3.1),
    },
    # Lift: zero level of the model minus the ground at its origin.
    'strassenbahnmuseum': {
        'strassenbahnmuseum': (('Tram halls', 'Gate front', 'Staff building', 'Arcade', 'Sign',), (-30, 0), -0.2),
    },
    'lutherkirche-fellbach': {
        'lutherkircheFellbach': (('Nave', 'Choir', 'Sacristy', 'Tower', 'Lantern',), (0, 0), 0.3),
    },
    'sv-versicherung': {
        'svVersicherung': (('East wing', 'Middle wing', 'West block', 'South block', 'Stair block', 'Entrance canopy', 'Garden terrace',), (20, 10), -3.05),
    },
    # Lift: zero level of the model minus the ground at its origin.
    'berger-kirche': {
        'bergerKirche': (('Nave', 'Choir', 'Tower', 'Bell storey', 'Openwork spire', 'Churchyard',), (0, 0), 0.5),
    },
    'stadtpalais': {
        'stadtpalais': (('Front block', 'Middle front', 'Portico', 'Rear block', 'Roofs',), (0, 0), 0.9),
    },
    'mineralbad-leuze': {
        'mineralbadLeuze': (('Bath halls', 'Pools', 'Drums', 'Steel chimney', 'Entrance', 'Bridge buildings', 'Riverside', 'Hajek sculpture',), (0, -30), 1.3),
    },
    # Lift: zero level of the model minus the ground at its origin.
    'flora-fauna': {
        'floraFauna': (('Pavilion', 'Roof', 'Space frame', 'Beer garden', 'Forecourt',), (0, 0), 0.2),
    },
    'steigkirche': {
        'steigkirche': (('Church hall', 'Altar block', 'Parish rooms', 'Bell tower', 'Forecourt',), (0, 0), -0.6),
    },
    'mineralbad-berg': {
        'mineralbadBerg': (('Wings', 'Vestibule', 'Roof', 'Pool court', 'Summer café', 'Forecourt',), (0, 30), -0.4),
    },
    # Lift: zero level of the model above the ground at its origin.
    'merz-akademie': {
        'merzAkademie': (('Long range', 'East wing', 'West wing', 'Entrance wing', 'Annex', 'Conservatory', 'Chimneys',), (0, 0), 0.5),
    },
    'wagenhallen': {
        'wagenhallen': (('North hall', 'Second hall', 'Third hall', 'South hall', 'Lean-to', 'Court building', 'New studios', 'Yard',), (0, 0), 0.6),
    },
    'auferstehungskirche-rot': {
        'auferstehungskircheRot': (('Nave', 'Porch', 'Choir', 'Tower', 'Forecourt',), (0, 0), 0.2),
    },
    # Zero levels of 286.0, 290.6 and 276.2 m, minus the ground at each origin.
    'st-georg': {
        'stGeorg': (('Nave', 'Aisle', 'Entrance block', 'Roofs', 'Sacristy and chapel', 'Tower', 'Church steps', 'Parish hall', "Priest's house",), (0, 0), -0.8),
    },
    'schwabenlandhalle': {
        'schwabenlandhalle': (('Main floor', 'Sign', 'Street wing', 'Foyer roof', 'Great hall', 'Stage house', 'Roof lanterns',), (0, 0), -0.3),
    },
    'matthaeuskirche': {
        'matthaeuskirche': (('Nave', 'Transept', 'Crossing tower', 'Choir', 'Vestries', 'Stair turrets', 'Tower', 'Spire',), (0, 0), -0.1),
    },
    # Zero levels of 222.6, 270.9 and 439.0 m, minus the ground at each origin.
    'mineralbad-cannstatt': {
        'mineralbadCannstatt': (('White wings', 'Glass hall', 'Round towers',), (0, 0), -1.5),
    },
    # Raised out of its hollow: the app's ground there follows the U12.
    'museum-loewentor': {
        'museumLoewentor': (('Ground floor', 'Copper band', 'Roof lights', 'Concrete blocks', 'Boulders',), (0, 0), 3.5),
    },
    'fontana-hotel': {
        'fontanaHotel': (('High tower', 'Ground floors', 'Lower tower', 'Roof plant', 'Conference wing', 'Entrance canopy',), (0, 0), -0.9),
    },
    # Zero levels of 265.0, 230.3 and 235.2 m, minus the ground at each origin.
    'liederhalle': {
        'liederhalle': (('Beethovensaal', 'Mozartsaal', 'Silchersaal', 'Foyers', 'Entrance canopy', 'Pavilion', 'Covered walk'), (0, 0), 1.3),
        'hegelsaal': (('Congress centre',), (-45, 75), -0.11),
    },
    'lutherkirche': {
        'lutherkirche': (('Nave', 'Finials', 'Roofs', 'Stair turret', 'Gabled aisle', 'Choir', 'Parish rooms', 'Tower'), (0, 0), 0.0),
    },
    'gaisburger-kirche': {
        'gaisburgerKirche': (('Church body', 'Entrance front', 'Roofs', 'Apse', 'Vestry', 'Tower'), (0, 0), 1.2),
    },
    # Zero levels of 225.0, 226.2 and 402.8 m, minus the ground at each origin.
    'schleyerhalle': {'schleyerhalle': (('Schleyer-Halle', 'Folded roof', 'Low wings', 'Porsche-Arena', 'Grass bank'), (0, 0), -2.1)},
    'kursaal': {'kursaal': ((
        'Grosser Kursaal', 'Round portico', 'Glazed link', 'Kleiner Kursaal', 'Entrance terrace', 'Restaurant wing', 'Roofs', 'Rider statue'), (0, 0), -0.8)},
    'flughafen-terminals': {'airportTerminals': (('Terminal', 'Concourse', 'Apron lounge', 'Passenger bridges', 'Road front'), (70.3, -124.5), -4.28)},
    # The origin is the middle of the span, on the motorway. The app draws its own track, ramps and roads.
    'stadtbahnbruecke-a8': {'a8Arch': (('Deck', 'Arches', 'Hangers'), (163.63, 244.07))},
    'si-centrum': {
        'siSlab': (('Office slab', 'Spa'), (-76, -71)), 'siCasino': ('Casino', (-150, -60)),
        'siTheatre': (('Hotel tower', 'Arcade', 'Apollo'), (53, -82)), 'siPalladium': ('Palladium', (37, 70)),
        'siCinema': ('Cinema', (63, 64)), 'siSuites': ('Suites', (-20, 126)),
        'siColonnade': ('Colonnade', (60, 95), 0, (-.0154, -.0272)),
    },
}
# Ground around each older model, in metres above the ground at its origin: every 20 m from the south-west corner
# (Terrarium tiles). Newer models settle their foundations in their own build script instead.
GROUND = json.loads((ROOT / 'tools/landmark-ground.json').read_text())


def settle(key, points):
    """End foundations 1 m below the ground. The app's base ground hides nothing, so deeper ones would show in full."""
    if key not in GROUND:
        return points
    east, north, rows = (GROUND[key][k] for k in ('east', 'north', 'rows'))

    def ground(x, y):
        i = min(max((x - east) / 20, 0), len(rows[0]) - 1.001)
        j = min(max((y - north) / 20, 0), len(rows) - 1.001)
        a, b, u, v = int(i), int(j), i % 1, j % 1
        return ((rows[b][a] * (1 - u) + rows[b][a + 1] * u) * (1 - v)
                + (rows[b + 1][a] * (1 - u) + rows[b + 1][a + 1] * u) * v)
    columns = {}
    for x, y, z, base in points:
        columns.setdefault((round(x, 1), round(y, 1)), []).append(z)
    settled = []
    for x, y, z, base in points:
        level = ground(x, y)
        if base and z < level - 1:  # stay below the wall that stands on the foundation
            above = min((h for h in columns[round(x, 1), round(y, 1)] if h > z + 1), default=level)
            z = max(z, min(level - 1, above - .3))
        settled.append((x, y, z))
    return settled


wanted = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else FILES

for name in wanted:
    models = FILES[name]
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / f'blender/buildings/{name}.blend'))
    result = {}
    for key, (prefix, (east, north), *rest) in models.items():
        lift, (fall_east, fall_north) = (*rest, *(0, (0, 0))[len(rest):])
        parts, points = [], []
        for collection in bpy.context.scene.collection.children:
            if not collection.name.startswith(prefix):
                continue
            for obj in collection.objects:
                parts.append((obj.data, len(points)))
                for v in obj.data.vertices:
                    x, y = v.co.x - east, v.co.y - north
                    # Everything well below a block's floor is foundation; the power station follows its slope.
                    base = v.co.z < -1.5 or key == 'muensterPowerStation'
                    points.append((x, y, v.co.z + lift + x * fall_east + y * fall_north, base))
        # App axes: x west, y up, z north, as in projectGeo.
        points = [(round(-x * 1000), round(z * 1000), round(y * 1000)) for x, y, z, *_ in settle(key, points)]
        index, triangles = {}, []
        for mesh, first in parts:
            shader = next(n for n in mesh.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            color = shader.inputs['Base Color'].default_value[:3]
            rgb = sum(round(v * 255) << (16 - 8 * i) for i, v in enumerate(color))
            mesh.calc_loop_triangles()
            for tri in mesh.loop_triangles:
                corners = [points[first + i] for i in tri.vertices]
                if len(set(corners)) == 3:
                    triangles.extend([*(index.setdefault(p, len(index)) for p in corners), rgb])
        size = [round((max(p[a] for p in index) - min(p[a] for p in index)) / 1000, 3) for a in range(3)]
        result[key] = dict(size=size, triangles=triangles, mm=[c for p in index for c in p])
        print('MODEL', key, size, len(triangles) // 4)
    path = ROOT / f'public/data/scenery/{name}.json.gz'
    with path.open('wb') as stream, gzip.GzipFile(fileobj=stream, mode='wb', mtime=0) as output:
        output.write(json.dumps(result, separators=(',', ':')).encode())
    print('MODEL FILE', path.name, path.stat().st_size)
