"""Export the Hauptbahnhof terminus with its building site as one fixed GLB.

blender -b blender/stations/stuttgart-hauptbahnhof-kopfbahnhof.blend --python tools/export-hauptbahnhof-terminus.py

The scene is level. The export gives it the fall of the real terrain (see `fall`, mirrored in
src/world/scenery/hauptbahnhofSite.ts) and cuts it to the site areas, because the app keeps its own
streets, park and houses around it.
"""
import gzip
import json
import math
import tempfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SITE = json.loads((ROOT / 'src/world/scenery/hauptbahnhof-site.json').read_text())
OUT = ROOT / 'public/data/stations/hauptbahnhof-terminus.glb.gz'
source = bpy.context.scene

DROPPED_COLLECTIONS = {'Surroundings', 'Cameras and light'}
# The app's park has its own paths, and its own ground starts where the site ends.
DROPPED = ('Schlossgarten footbridge', 'Roads', 'Road markings', 'Rail webs', 'Mast bases')
CLIPPED = ('Ground', 'Forecourt paving', 'Track field', 'Rail heads', 'Sleepers', 'Ballast field', 'Contact wires', 'Catenary wires')
# Thin beams, built of six faces each: bottom, side, top, side, end, end.
THIN_BEAMS = ('Shell grid', 'Light eye mullions', 'Tower shell ribs', 'Lattice masts', 'Tower cranes', 'Catenary wires',
              'Contact wires', 'Head spans', 'Edge protection railing', 'Walkway handrails', 'Crane ropes')
# Glass and lettering must keep their own faces.
UNMERGED = ('Lettering', 'Ballast field', 'Sleepers')
RAIL_FOOT_M = SITE['railTopM'] - .14
TEXTURES = {  # brick width, course height, joint, bricks per tile, courses per tile, tint range
    'Muschelkalk ashlar': (1.25, .5, .02, 4, 8, .13), 'Hall interior brick': (.5, .16, .014, 6, 12, .16), 'Paving slabs': (.8, .8, .014, 4, 4, .05)}
SOFT = ('Concrete', 'Light concrete', 'Platform asphalt', 'Track ballast', 'Site gravel', 'Roof felt')


def fall(x, y):
    f = SITE['fall']
    return -f['alongTracks'] * max(0, y - f['alongTracksFromM']) - f['towardsPark'] * max(0, x - f['towardsParkFromM'])


def clip(face, axis, limit, sign):
    result = []
    for a, b in zip(face, face[1:] + face[:1]):
        da, db = (a[0][axis] - limit) * sign, (b[0][axis] - limit) * sign
        if da >= 0:
            result.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            result.append((a[0].lerp(b[0], t), a[1].lerp(b[1], t)))
    return result


def cut_to_site(face):
    parts = []
    for x0, x1, y0, y1 in SITE['areas']:
        part = clip(clip(clip(clip(face, 0, x0, 1), 0, x1, -1), 1, y0, 1), 1, y1, -1) if face else []
        if len(part) >= 3:
            parts.append(part)
    return parts


batches = {}
for obj in source.objects:
    if obj.type != 'MESH' or obj.users_collection[0].name in DROPPED_COLLECTIONS or obj.name.startswith(DROPPED):
        continue
    name, mesh = obj.name, obj.data
    if name.startswith('Tree'):
        continue
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    if name.startswith(THIN_BEAMS):
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index % 6 in (0, 4, 5)], context='FACES')
    elif name.startswith('Sleepers'):
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index % 4], context='FACES')
    elif name.startswith('Rail heads'):
        bm.normal_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.5], context='FACES')
        # Head, web and foot read as one bar from any distance the app shows.
        for v in bm.verts:
            if v.co.z < SITE['railTopM'] - .02:
                v.co.z = RAIL_FOOT_M
    elif name.startswith('Ballast field'):
        for v in bm.verts:
            v.co.z = SITE['railTopM'] - .215
    if not name.startswith('Lettering') and not name.startswith('Sleepers'):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.7), verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'})
    # Folds of the fall need edges to bend along.
    for co, no in (((0, SITE['fall']['alongTracksFromM'], 0), (0, 1, 0)), ((SITE['fall']['towardsParkFromM'], 0, 0), (1, 0, 0))):
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=co, plane_no=no, dist=.0005)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    material = mesh.materials[0]
    vertices, faces, uvs, index = batches.setdefault(material.name, ([], [], [], {}))
    textured = material.name in TEXTURES
    for face in bm.faces:
        corners = [(l.vert.co.copy(), l[uv].uv.copy()) for l in face.loops]
        for part in cut_to_site(corners) if name.startswith(CLIPPED) else [corners]:
            polygon = []
            for p, t in part:
                # glTF x points left of the station frame and z along the tracks.
                position = (round(-p.x, 3), round(-p.y, 3), round(p.z + fall(p.x, p.y), 3))
                key = (position, (round(t.x, 3), round(t.y, 3))) if textured else position
                if key not in index:
                    index[key] = len(vertices)
                    vertices.append(position)
                    uvs.append(t)
                polygon.append(index[key])
            polygon = list(dict.fromkeys(polygon))
            if len(polygon) >= 3:
                faces.append(polygon)
    bm.free()


def brick_image(name, colour):
    """A small tile that repeats every few bricks, in place of Blender's procedural bricks."""
    import random
    width, course, joint, across, up, tint = TEXTURES[name]
    size_u, size_v = width * across, course * up
    w, h = 256, 256
    rnd = random.Random(4)
    shade = [[1 + rnd.uniform(-tint, tint) for _ in range(across)] for _ in range(up)]
    image = bpy.data.images.new(name, w, h)
    srgb = lambda c: 12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055
    pixels = []
    for j in range(h):
        v = (j + .5) / h * size_v
        row = int(v / course)
        for i in range(w):
            u = (i + .5) / w * size_u + (width / 2 if row % 2 and width != course else 0)
            column = int(u / width) % across
            du, dv = u % width, v % course
            joint_here = du < max(joint, size_u / w) or dv < max(joint, size_v / h)
            tone = .72 if joint_here else shade[row][column] * (1 + rnd.uniform(-.035, .035))
            pixels += [srgb(min(1, c * tone)) for c in colour] + [1]
    image.pixels = pixels
    image.pack()
    return image, (size_u, size_v)


runtime = bpy.data.scenes.new('Runtime')
bpy.context.window.scene = runtime
root = bpy.data.objects.new('Terminus', None)
runtime.collection.objects.link(root)
count = 0
for name, (vertices, faces, uvs, _) in sorted(batches.items()):
    if not faces:
        continue
    original = bpy.data.materials[name]
    old = next(n for n in original.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
    # The lawn takes the colour of the app's park, which has no baked fill light.
    colour = (.0705, .148, .0565) if name == 'Grass' else original.diffuse_color[:3]
    material = bpy.data.materials.new(name + ' runtime')
    material.use_backface_culling = False
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    for key in ('Base Color', 'Roughness', 'Metallic', 'Alpha', 'Emission Color', 'Emission Strength'):
        surface.inputs[key].default_value = old[key].default_value
    # The app's sun is stronger than the scene's, and polished metal has little to reflect there.
    surface.inputs['Metallic'].default_value = min(old['Metallic'].default_value, .35)
    surface.inputs['Emission Strength'].default_value = min(old['Emission Strength'].default_value, 1.5)
    surface.inputs['Base Color'].default_value = (*(c * .8 for c in colour), 1)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    if name in TEXTURES:
        image, (size_u, size_v) = brick_image(name, [c * .8 for c in colour])
        node = nodes.new('ShaderNodeTexImage')
        node.image = image
        links.new(node.outputs['Color'], surface.inputs['Base Color'])
        layer = mesh.uv_layers.new(name='UVMap').data
        for loop in mesh.loops:
            u, v = uvs[loop.vertex_index]
            layer[loop.index].uv = (u / size_u, v / size_v)
    mesh.update()
    if name in SOFT:
        colors = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
        rgb = []
        for x, y, z in vertices:
            tone = .92 + .05 * math.sin(1.3 * x + 1.7 * y) + .03 * math.cos(2.3 * x - 1.9 * y)
            rgb.extend((tone, tone, tone, 1))
        colors.data.foreach_set('color', rgb)
        mesh.color_attributes.active_color = colors
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = root
    runtime.collection.objects.link(obj)
    mesh.calc_loop_triangles()
    count += len(mesh.loop_triangles)

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'terminus.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_lights=False,
                              export_vertex_color='ACTIVE', export_image_format='JPEG', export_jpeg_quality=80)
    data = path.read_bytes()
    OUT.write_bytes(gzip.compress(data, compresslevel=8, mtime=0))
print('EXPORTED', OUT.name, round(OUT.stat().st_size / 1e6, 2), 'MB gzipped', round(len(data) / 1e6, 1), 'MB', count, 'triangles', len(runtime.objects) - 1, 'meshes')
