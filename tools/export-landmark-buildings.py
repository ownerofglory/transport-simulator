"""Export the Fernsehturm and Milaneo to compressed scenery models.

Run: blender -b --python tools/export-landmark-buildings.py
"""
import bpy
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# File, model key -> (collection name start, origin in Blender metres). Milaneo's blocks stand at different
# heights, so each origin is the point whose ground height suits its block.
FILES = {
    'fernsehturm': {'fernsehturm': ('0', (0, 0))},
    'milaneo': {'milaneoEast': ('East', (90, -20)), 'milaneoCentre': ('Centre', (0, 0)), 'milaneoWest': ('West', (-90, 0))},
}

for name, models in FILES.items():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / f'blender/buildings/{name}.blend'))
    result = {}
    for key, (prefix, (east, north)) in models.items():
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
                points = [(round((east - v.co.x) * 1000), round(v.co.z * 1000), round((v.co.y - north) * 1000)) for v in mesh.vertices]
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
