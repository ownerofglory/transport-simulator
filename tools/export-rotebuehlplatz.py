"""Export Rotebühlplatz as material batches in straight, track-relative coordinates."""
import gzip
import math
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/rotebuehlplatz-stadtbahn.glb.gz'
scene = bpy.context.scene
assert scene.name == 'Rotebühlplatz · Stadtmitte'

for obj in scene.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 2
        obj.data.extrude = 0

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}


def track_coordinates(point):
    y = point.y
    offset = .0013 * max(0, y - 19) ** 2 - .0009 * max(0, -y - 26) ** 2
    # In glTF the forward direction is +Z, toward Rathaus.
    return (offset - point.x, -y, point.z)


for collection in scene.collection.children:
    section = 'RunningWay' if collection.name.startswith('01') else 'Station'
    for obj in collection.objects:
        if obj.type not in {'MESH', 'CURVE', 'FONT'}:
            continue
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        if mesh is None:
            continue
        positions = [track_coordinates(obj.matrix_world @ vertex.co) for vertex in mesh.vertices]
        for face in mesh.polygons:
            if obj.name.startswith('Track stone') and face.index // 6 % 5:
                continue
            if obj.name.startswith('Raised tactile ribs') and face.index // 18 % 2:
                continue
            material = mesh.materials[face.material_index]
            vertices, faces, smoothing, index = batches.setdefault((section, material), ([], [], [], {}))
            polygon = []
            for vert in face.vertices:
                point = positions[vert]
                key = (*[round(coordinate, 6) for coordinate in point], face.use_smooth)
                if key not in index:
                    index[key] = len(vertices)
                    vertices.append(point)
                polygon.append(index[key])
            if len(set(polygon)) >= 3:
                faces.append(polygon)
                smoothing.append(face.use_smooth)
        ev.to_mesh_clear()

export = bpy.data.scenes.new('Rotebühlplatz Runtime')
bpy.context.window.scene = export
parents = {}
for (section, material), (vertices, faces, smooth, _) in batches.items():
    if section not in parents:
        parent = bpy.data.objects.new(section, None)
        export.collection.objects.link(parent)
        parents[section] = parent
    mesh = bpy.data.meshes.new(section + ' · ' + material.name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', smooth)
    mesh.validate(verbose=False)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    export.collection.objects.link(obj)
    obj.parent = parents[section]
    surface = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for socket in (surface.inputs['Base Color'], surface.inputs['Normal']):
        for link in list(socket.links):
            material.node_tree.links.remove(link)
    if material.name.startswith(('Travertine floor', 'Burnt orange', 'Polished edge', 'Stadtbahn ballast')):
        colors = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
        rgb = []
        for x, y, z in vertices:
            tone = .90 + .035 * math.sin(13 * x + 17 * y + 11 * z) + .040 * math.cos(23 * x - 19 * y)
            rgb.extend((tone, tone, tone, 1))
        colors.data.foreach_set('color', rgb)
        mesh.color_attributes.active_color = colors

assert 'Station' in parents and 'RunningWay' in parents
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
                            export_lights=False, export_texcoords=False, export_vertex_color='ACTIVE')
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
print(OUT, OUT.stat().st_size)
