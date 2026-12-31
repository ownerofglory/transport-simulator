"""Export streets of houses that share their parts.

Run: blender -b --python tools/export-street-houses.py [-- name …]
"""
import bpy
import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STREETS = json.loads((ROOT / 'tools/street-houses.json').read_text())
wanted = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else STREETS


def rgb(material):
    shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    return sum(round(v * 255) << (16 - 8 * i) for i, v in enumerate(shader.inputs['Base Color'].default_value[:3]))


def pack(meshes, east=0, north=0, tinted=False):
    "app axes: x west, y up, z north; the first material of a part is white and takes the colour of each copy"
    index, triangles = {}, []
    for mesh in meshes:
        colours = [rgb(m) for m in mesh.materials]
        if tinted:
            colours[0] = 0xffffff
        points = [(round((east - v.co.x) * 1000), round(v.co.z * 1000), round((v.co.y - north) * 1000)) for v in mesh.vertices]
        mesh.calc_loop_triangles()
        for tri in mesh.loop_triangles:
            corners = [points[i] for i in tri.vertices]
            if len(set(corners)) == 3:
                triangles.extend([*(index.setdefault(p, len(index)) for p in corners), colours[tri.material_index]])
    size = [round((max(p[a] for p in index) - min(p[a] for p in index)) / 1000, 3) for a in range(3)]
    return dict(size=size, triangles=triangles, mm=[c for p in index for c in p])


for name in wanted:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / f'blender/buildings/{name}.blend'))
    lat, lon = STREETS[name]['origin']
    used = {ob.data.name for c in bpy.context.scene.collection.children if 'osm' in c for ob in c.objects if ob.data.name.startswith('Part · ')}
    used |= {'Part · ' + bpy.data.meshes[m]['far'] for m in used if bpy.data.meshes[m]['far']}
    names = sorted(used)
    parts = {m[7:]: pack([bpy.data.meshes[m]], tinted=True) for m in names}
    far = {m[7:]: bpy.data.meshes[m]['far'] or (m[7:] if m.startswith('Part · Far') else None) for m in names}
    colours, houses = {}, []
    for c in bpy.context.scene.collection.children:
        if 'osm' not in c:
            continue
        ring = list(c['outline'])
        east, north = sum(ring[::2]) / len(ring) * 2, sum(ring[1::2]) / len(ring) * 2
        copies = []
        for ob in c.objects:
            if ob.data.name in used:
                at, turn, scale = ob.matrix_world.decompose()
                copies += [names.index(ob.data.name), round((east - at.x) * 1000), round(at.z * 1000), round((at.y - north) * 1000),
                           round(turn.to_euler().z * 1000), round(scale.x * 100), round(scale.z * 100),
                           colours.setdefault(rgb(ob.material_slots[0].material), len(colours))]
        outline = [round((east - v if i % 2 == 0 else v - north) * 1000) for i, v in enumerate(ring)]
        shell = pack([ob.data for ob in c.objects if ob.data.name not in used], east, north)
        mm = shell['mm']
        for i in range(0, len(mm), 3):                                         # the app finds each foundation corner by its exact position
            if mm[i + 1] == -20000:
                mm[i], mm[i + 2] = min(zip(outline[::2], outline[1::2]), key=lambda p: math.dist(p, (mm[i], mm[i + 2])))
        houses.append(dict(
            id=c['osm'], lat=round(lat + north / 111320, 7), lon=round(lon + east / 111320 / math.cos(math.radians(lat)), 7),
            ring=outline, front=list(c['front']), shell=shell, parts=copies))
    path = ROOT / f'public/data/scenery/{name}.json.gz'
    with path.open('wb') as stream, gzip.GzipFile(fileobj=stream, mode='wb', mtime=0) as output:
        output.write(json.dumps(dict(parts=parts, far=far, colours=list(colours), houses=houses), separators=(',', ':')).encode())
    lats, lons = ([lat + v / 111320 for h in STREETS[name]['houses'] for _, v in h['ring']],
                  [lon + v / 111320 / math.cos(math.radians(lat)) for h in STREETS[name]['houses'] for v, _ in h['ring']])
    print('STREET', name, len(houses), 'houses', sum(len(h['parts']) for h in houses) // 8, 'copies of', len(parts), 'parts', path.stat().st_size, 'bytes',
          'shells', sum(len(h['shell']['triangles']) for h in houses) // 4, 'bounds', [round(f(v), 5) for v in (lats, lons) for f in (min, max)])
