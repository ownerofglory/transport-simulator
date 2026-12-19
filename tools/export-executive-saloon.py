"""Export the open executive saloon scene for ambient road traffic.

Blender -b blender/traffic/executive-saloon-refined.blend --python-exit-code 1 \
    --python tools/export-executive-saloon.py
"""
import gzip
import sys
import tempfile
from pathlib import Path

import bpy

tools = Path(__file__).resolve().parent
sys.path.insert(0, str(tools))
from vehicle_gltf_export import VehicleGltf, orientation

source = bpy.context.scene
asset = next(group for group in source.collection.children if group.name.startswith('Executive saloon'))
objects = sorted(asset.all_objects, key=lambda obj: obj.name)
wheel_pivots = [obj for obj in objects if obj.type == 'EMPTY' and obj.name.startswith('Wheel pivot')]
if len(wheel_pivots) != 4:
    raise ValueError('Expected four wheel pivots in the saloon collection')

# Work on temporary copies so export can run in the Blender MCP session.
copies = []
try:
    for original in objects:
        if original.type not in ('MESH', 'CURVE'):
            continue
        obj = original.copy()
        bpy.context.scene.collection.objects.link(obj)
        copies.append(obj)
        if obj.type == 'CURVE':
            obj.data = original.data.copy()
            obj.data.bevel_resolution = 0
        elif len(obj.data.polygons) > 400:
            simplify = obj.modifiers.new('Traffic mesh reduction', 'DECIMATE')
            simplify.ratio = .44
    bpy.context.view_layer.update()

    def group(obj):
        return obj.parent if obj.parent in wheel_pivots else 'body'

    def origin(key):
        return key.matrix_world.translation if key != 'body' else (0, 0, 0)

    gltf = VehicleGltf(lambda name: .79 if name.startswith('Smoked automotive glass') else None)
    root = gltf.add_root('Executive saloon', 0)
    root['extras']['wheelRadiusM'] = .351
    for key, parts in gltf.collect(copies, group, origin).items():
        node = {'name': 'Body'} if key == 'body' else {
            'name': 'Wheel',
            'translation': orientation(origin(key)),
        }
        gltf.add_mesh(root, node, parts)

    if len(root['children']) != 5:
        raise ValueError('Expected a body and four independent wheels')
    destination = tools.parent / 'public/data/vehicles/executive-saloon.glb.gz'
    with tempfile.TemporaryDirectory() as temporary:
        raw = Path(temporary) / 'executive-saloon.glb'
        gltf.write(raw)
        destination.write_bytes(gzip.compress(raw.read_bytes(), compresslevel=9, mtime=0))
    print(f'{destination.name}: {destination.stat().st_size:,} compressed bytes')
finally:
    for obj in copies:
        curve_copy = obj.data if obj.type == 'CURVE' else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if curve_copy:
            bpy.data.curves.remove(curve_copy)
