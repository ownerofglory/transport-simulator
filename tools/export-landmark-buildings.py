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
    'si-centrum': {
        'siSlab': (('Office slab', 'Spa'), (-76, -71)), 'siCasino': ('Casino', (-150, -60)),
        'siTheatre': (('Hotel tower', 'Arcade', 'Apollo'), (53, -82)), 'siPalladium': ('Palladium', (37, 70)),
        'siCinema': ('Cinema', (63, 64)), 'siSuites': ('Suites', (-20, 126)),
        'siColonnade': ('Colonnade', (60, 95), 0, (-.0154, -.0272)),
    },
}
wanted = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else FILES

for name in wanted:
    models = FILES[name]
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / f'blender/buildings/{name}.blend'))
    result = {}
    for key, (prefix, (east, north), *rest) in models.items():
        lift, (fall_east, fall_north) = (*rest, *(0, (0, 0))[len(rest):])
        index, triangles = {}, []
        for collection in bpy.context.scene.collection.children:
            if not collection.name.startswith(prefix):
                continue
            for obj in collection.objects:
                mesh = obj.data
                shader = next(n for n in mesh.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                color = shader.inputs['Base Color'].default_value[:3]
                rgb = sum(round(v * 255) << (16 - 8 * i) for i, v in enumerate(color))
                # App axes: x west, y up, z north, as in projectGeo.
                points = [(round((east - v.co.x) * 1000),
                           round((v.co.z + lift + (v.co.x - east) * fall_east + (v.co.y - north) * fall_north) * 1000),
                           round((v.co.y - north) * 1000)) for v in mesh.vertices]
                mesh.calc_loop_triangles()
                for tri in mesh.loop_triangles:
                    corners = [points[i] for i in tri.vertices]
                    if len(set(corners)) == 3:
                        triangles.extend([*(index.setdefault(p, len(index)) for p in corners), rgb])
        size = [round((max(p[a] for p in index) - min(p[a] for p in index)) / 1000, 3) for a in range(3)]
        result[key] = dict(size=size, triangles=triangles, mm=[c for p in index for c in p])
        print('MODEL', key, size, len(triangles) // 4)
    path = ROOT / f'public/data/scenery/{name}.json.gz'
    with path.open('wb') as stream, gzip.GzipFile(fileobj=stream, mode='wb', mtime=0) as output:
        output.write(json.dumps(result, separators=(',', ':')).encode())
    print('MODEL FILE', path.name, path.stat().st_size)
