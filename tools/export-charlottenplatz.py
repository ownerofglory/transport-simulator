"""Export both connected Charlottenplatz levels from the editable Blender scene."""
import gzip
import math
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/charlottenplatz-stadtbahn.glb.gz'
scene = bpy.context.scene
lower = scene.collection.children.get('Untere Ebene · Gleise 1 & 2')
assert lower and len(lower.children), 'Open the combined Charlottenplatz station before exporting.'
for obj in scene.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 2
        obj.data.extrude = 0
    elif obj.type == 'CURVE':
        obj.data.bevel_resolution = min(1, obj.data.bevel_resolution)
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}
heading = math.radians(111)
sine, cosine = math.sin(heading), math.cos(heading)


def add_polygon(section, material, points, smooth):
    vertices, faces, smoothing, index = batches.setdefault((section, material), ([], [], [], {}))
    face = []
    for point in points:
        key = (*[round(coordinate, 6) for coordinate in point], smooth)
        if key not in index:
            index[key] = len(vertices)
            vertices.append(point)
        face.append(index[key])
    if len(set(face)) >= 3:
        faces.append(face)
        smoothing.append(smooth)


def export_object(obj, is_lower, running_way):
    if obj.type not in {'MESH', 'CURVE', 'FONT'} or obj.name.startswith('Distant blind tunnel'):
        return
    level = 'Lower' if is_lower else 'Upper'
    section = level + 'RunningWay' if running_way else 'Station'
    meter_rail = obj.name.endswith(('Meterspur · Steg', 'Meterspur · Kopf'))
    if meter_rail:
        section = 'MeterRail' + obj.name[0]
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        return
    positions = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    if 'edge fascia' in obj.name:
        # The dark facing and deck share the same side in the authoring scene.
        # Move the facing toward the rails so the coplanar faces do not flicker.
        for point in positions:
            lateral = cosine * point.x + sine * (point.y - 23.30) if is_lower else point.x
            shift = math.copysign(.012, lateral)
            point.x -= shift * (cosine if is_lower else 1)
            if is_lower:
                point.y -= shift * sine
    coarse_ballast = obj.name.startswith(('Coarse track stone', 'Track stone'))
    for polygon in mesh.polygons:
        if (coarse_ballast and polygon.index // 6 % 5) or (
                obj.name.startswith('Tactile ceramic raised ribs') and polygon.index // 24 % 2):
            continue
        points = [positions[i].copy() for i in polygon.vertices]
        if running_way:
            start, end = (-34, 56) if is_lower else (-50, 70)
            along = [-sine * p.x + cosine * (p.y - 23.30) if is_lower else p.y for p in points]
            if max(along) < start or min(along) > end:
                continue
            for point, distance in zip(points, along):
                shift = min(end, max(start, distance)) - distance
                if is_lower:
                    point.x -= shift * sine
                    point.y += shift * cosine
                else:
                    point.y += shift
        material = mesh.materials[polygon.material_index]
        # Rotate the source so glTF +Z follows the upper route towards Olgaeck.
        add_polygon(section, material, [(-p.x, -p.y, p.z) for p in points], polygon.use_smooth)
    evaluated.to_mesh_clear()


for collection in scene.collection.children:
    if collection == lower:
        continue
    for obj in collection.objects:
        running_way = (collection.name == 'Track & catenary' and
                       not obj.name.startswith(('Contact', 'Catenary', 'Ceiling brackets', 'Centre fence', 'Tunnel signal')))
        export_object(obj, False, running_way)

for collection in lower.children:
    for obj in collection.objects:
        running_way = (collection.name == 'UE · Gleise & Fahrleitung' and
                       not obj.name.startswith(('Contact', 'Wire', 'Catenary', 'Lower level signal', 'Lower signal')))
        export_object(obj, True, running_way)

export = bpy.data.scenes.new('Charlottenplatz Runtime')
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
    if material.name.startswith(('Terrazzo', 'Track ballast', 'Untere Ebene · buff', 'Untere Ebene · satin',
                                 'Honey-beige ceramic', 'Exposed aggregate')):
        color = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
        colors = []
        for x, y, z in vertices:
            tone = .88 + .034 * math.sin(11 * x + 17 * y + 13 * z) + .032 * math.cos(19 * x - 21 * y)
            colors.extend((tone, tone, tone, 1))
        color.data.foreach_set('color', colors)
        mesh.color_attributes.active_color = color

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
                            export_lights=False, export_texcoords=False, export_vertex_color='ACTIVE')
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
print(OUT, OUT.stat().st_size)
