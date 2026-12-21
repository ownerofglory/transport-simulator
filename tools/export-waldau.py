"""Export the Waldau scene in route coordinates from its Blender source."""
import gzip
import math
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/waldau-stadtbahn.glb.gz'
scene = bpy.context.scene
assert scene.name == 'Waldau · Stadtbahn'

for obj in scene.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 2
        obj.data.extrude = 0

RUNNING_WAY = (
    'Rail head', 'Oxide rail web', 'Concrete sleepers',
    'Rail fasteners', 'Coarse track aggregate', 'Ballast bed',
)


def coordinates(point, name):
    x, y, z = point
    if name.startswith('Tunnel portal piers') and abs(x) < 3.2 and abs(y) > 52:
        y = math.copysign(52, y)
    if name.startswith(RUNNING_WAY + ('Continuous overhead wire', 'Wire droppers')):
        # Remove the illustrative tunnel curve. The browser supplies the real alignment.
        x -= math.copysign(1.3 * (max(0, abs(y) - 42) / 25) ** 2, y)
    along = math.copysign(abs(y) + max(0, abs(y) - 52) * 13 / 15, y)
    # Match the simulator's 80 m island and 30 m approach taper at both ends.
    t = min(1, max(0, (abs(along) - 44) / 30))
    track = 5.3 - 3.2 * t * t * (3 - 2 * t)
    # Keep track gauge and outside clearance as the two tracks come together.
    inside = 3.8
    lateral = abs(x) + (track - 5.36) * min(1, abs(x) / inside)
    return -math.copysign(lateral, x), -along, z


def clip(face, plane, keep):
    result = []
    for a, b in zip(face, face[1:] + face[:1]):
        if keep(a.y, plane):
            result.append(a)
        if keep(a.y, plane) != keep(b.y, plane):
            result.append(a.lerp(b, (plane - a.y) / (b.y - a.y)))
    return result


def sections(face):
    lo = min(point.y for point in face)
    hi = max(point.y for point in face)
    if hi - lo <= 4:
        yield face
        return
    for start in range(math.floor(lo / 3) * 3, math.ceil(hi / 3) * 3, 3):
        part = clip(clip(face, start, float.__ge__), start + 3, float.__le__)
        if len(part) >= 3:
            yield part


bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}

for obj in scene.objects:
    if obj.type not in {'MESH', 'CURVE', 'FONT'}:
        continue
    section = 'RunningWay' if obj.name.startswith(RUNNING_WAY) else 'Station'
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    positions = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    for face in mesh.polygons:
        if obj.name.startswith('Coarse track aggregate') and face.index // 6 % 6:
            continue
        if obj.name.startswith('Sports fence ·') and not obj.name.endswith('top bar'):
            continue
        material = mesh.materials[face.material_index]
        vertices, polygons, smooth, index = batches.setdefault((section, material), ([], [], [], {}))
        for part in sections([positions[vertex] for vertex in face.vertices]):
            polygon = []
            for point in part:
                position = coordinates(point, obj.name)
                key = (*[round(value, 6) for value in position], face.use_smooth)
                if key not in index:
                    index[key] = len(vertices)
                    vertices.append(position)
                polygon.append(index[key])
            polygon = list(dict.fromkeys(polygon))
            if len(polygon) >= 3:
                polygons.append(polygon)
                smooth.append(face.use_smooth)
    evaluated.to_mesh_clear()

export = bpy.data.scenes.new('Waldau Runtime')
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

    tree = material.node_tree
    surface = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    output = next(node for node in tree.nodes if node.type == 'OUTPUT_MATERIAL')
    tree.links.new(surface.outputs[0], output.inputs['Surface'])
    for socket in (surface.inputs['Base Color'], surface.inputs['Normal']):
        for link in list(socket.links):
            tree.links.remove(link)
    if material.name.startswith(('Sand-grey square pavers', 'Exposed aggregate', 'Retaining wall', 'Spring grass')):
        colors = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
        rgb = []
        for x, y, z in vertices:
            tone = .90 + .060 * math.sin(13 * x + 17 * y + 11 * z) + .040 * math.cos(23 * x - 19 * y)
            rgb.extend((tone, tone, tone, 1))
        colors.data.foreach_set('color', rgb)
        mesh.color_attributes.active_color = colors

assert 'Station' in parents and 'RunningWay' in parents
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'waldau.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
                            export_lights=False, export_texcoords=False, export_vertex_color='ACTIVE')
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
print(OUT, OUT.stat().st_size)
