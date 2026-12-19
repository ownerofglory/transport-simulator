"""Export the Arnulf-Klett-Platz Blender study as the simulator's runtime station."""
import gzip
import math
import tempfile
from pathlib import Path

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/hauptbahnhof-stadtbahn.glb.gz'
SOURCE_COLLECTIONS = ('01', '02', '03', '04', '05', '06', '07', '08')
HALF_LENGTH = 56
TRACKS = [-9.08, -5.51, 5.51, 9.08]
DIRECTIONS = ['Börsenplatz', 'Staatsgalerie', 'Stadtbibliothek / Budapester Platz', 'Schlossplatz']

scene = bpy.context.scene
assert 'Arnulf-Klett-Platz' in scene.name, 'Open the platform hall scene before exporting.'
for obj in scene.objects:
    if obj.name.startswith('Example destination'):
        index = int(obj.name.rsplit('.', 1)[-1]) if '.' in obj.name else 0
        obj.data.body = DIRECTIONS[min(3, index // 6)]
        obj.data.size = .115
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}
for collection in scene.collection.children:
    if collection.name[:2] not in SOURCE_COLLECTIONS:
        continue
    for obj in collection.objects:
        if obj.type not in {'MESH', 'CURVE', 'FONT'}:
            continue
        if obj.name.startswith(('Example wait', 'Light trap', 'Trackside cable chase')):
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if not mesh or not mesh.polygons:
            evaluated.to_mesh_clear()
            continue
        matrix = obj.matrix_world
        coords = [matrix @ vert.co for vert in mesh.vertices]
        name = 'Station'
        if collection.name.startswith('02') and obj.name.startswith(('Gleis ', 'Angular individual ballast')):
            center = sum(v.x for v in coords) / len(coords)
            name = 'Track' + str(1 + min(range(4), key=lambda i: abs(TRACKS[i] - center)))
            if 'Angular individual ballast' in obj.name:
                evaluated.to_mesh_clear()
                continue
            for v in coords:
                v.y = max(-HALF_LENGTH, min(HALF_LENGTH, v.y))
        # Smooth long surfaces enough for the platform hall to follow the route spline.
        mesh.transform(matrix)
        if any(max(mesh.vertices[i].co.y for i in face.vertices) - min(mesh.vertices[i].co.y for i in face.vertices) > 10
               for face in mesh.polygons):
            bm = bmesh.new()
            bm.from_mesh(mesh)
            long_faces = [face for face in bm.faces if max(v.co.y for v in face.verts) - min(v.co.y for v in face.verts) > 10]
            if long_faces:
                for face in long_faces:
                    for vert in face.verts:
                        vert.tag = True
                for cut in range(-56, 57, 4):
                    # Only faces that actually cross this plane need splitting.
                    faces = [f for f in bm.faces if any(v.tag for v in f.verts)
                        and min(v.co.y for v in f.verts) < cut < max(v.co.y for v in f.verts)]
                    geom = set(faces)
                    for face in faces:
                        geom.update(face.verts)
                        geom.update(face.edges)
                    if geom:
                        outcome = bmesh.ops.bisect_plane(bm, geom=list(geom), dist=.00001,
                            plane_co=(0, cut, 0), plane_no=(0, 1, 0))
                        for element in outcome['geom_cut']:
                            if isinstance(element,bmesh.types.BMVert): element.tag = True
                bm.to_mesh(mesh)
            bm.free()
        for polygon in mesh.polygons:
            mat = mesh.materials[polygon.material_index]
            verts, faces = batches.setdefault((name, mat), ([], []))
            start = len(verts)
            for i in polygon.vertices:
                p = mesh.vertices[i].co.copy()
                if name.startswith('Track'):
                    p.y = max(-HALF_LENGTH, min(HALF_LENGTH, p.y))
                verts.append(p)
            faces.append(tuple(range(start, len(verts))))
        evaluated.to_mesh_clear()

# Add a continuous shadow trim above the photo-matched wall tiles. Short
# segments keep the trim flush to the route-curved panels in Explore.
trim = next(material for material in bpy.data.materials if material.name.startswith('Charcoal enamel'))
verts, polygons = batches.setdefault(('Station', trim), ([], []))
for side in (-1, 1):
    for y in range(-56, 56, 2):
        i = len(verts)
        x = side * 16.23
        verts.extend(((x, y, 4.08), (x, y+2, 4.08), (x, y+2, 4.51), (x, y, 4.51)))
        face = (i, i+1, i+2, i+3)
        polygons.append(face if side < 0 else face[::-1])

export = bpy.data.scenes.new('Hauptbahnhof Runtime')
bpy.context.window.scene = export
parents = {}
for (section, mat), (verts, faces) in batches.items():
    if section not in parents:
        parent = bpy.data.objects.new(section, None)
        export.collection.objects.link(parent)
        parents[section] = parent
    mesh = bpy.data.meshes.new(section + ' ' + mat.name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(mesh.name, mesh)
    export.collection.objects.link(obj)
    obj.parent = parents[section]
    # The source's procedural materials aren't portable to glTF. Bake a
    # restrained tint from world coordinates so flat granite and ballast keep texture.
    if mat.name.startswith(('Granite', 'Brown basalt', 'Orange', 'Warm grey', 'Rust-brown')):
        attr = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
        values = []
        for v in mesh.vertices:
            x,y,z = v.co
            tone = min(1.0, .94 + .026*math.sin(27*x+32*y+58*z) + .022*math.cos(10*x-21*y))
            values.extend((tone,tone,tone,1))
        attr.data.foreach_set('color', values)
        mesh.color_attributes.active_color = attr
    # Keep shader constants and remove procedural graphs the exporter can't serialize.
    nodes = mat.node_tree.nodes
    surface = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    for socket in (surface.inputs['Base Color'], surface.inputs['Normal']):
        for link in list(socket.links):
            mat.node_tree.links.remove(link)

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
        export_lights=False, export_texcoords=False, export_vertex_color='ACTIVE')
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=9, mtime=0))
print(OUT, OUT.stat().st_size)
