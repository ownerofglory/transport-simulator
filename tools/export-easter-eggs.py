"""Export the Easter-egg models for the app, near and far version of each figure in one GLB per scene.

for f in tunnel horse fans fair; do blender -b --python tools/export-easter-eggs.py -- $f; done

Every node carries at most four meshes, by kind of surface: 'matt', 'gloss', 'glow' (lamps that are always on)
and 'flash' (hazard and blue lights the app switches). Colours are vertex colours, so one material per kind will do.
"""
import gzip
import json
import math
import struct
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
which = sys.argv[-1]
FILES = dict(tunnel='police-operation', horse='horse-and-rider', fans='match-day-fans', fair='wasen-fairground')
bpy.ops.wm.open_mainfile(filepath=str(ROOT / f'blender/easter-eggs/{FILES[which]}.blend'))
source = next(s for s in bpy.data.scenes if s.name.startswith('Easter egg'))
bpy.context.window.scene = source
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
export = bpy.data.scenes.new('Runtime')
KINDS = ('matt', 'gloss', 'glow', 'flash')
runtime = {k: bpy.data.materials.new(k) for k in KINDS}
NEAR, FAR = 9000, 1500  # triangles per person


def shader(material):
    return next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def kind_of(material):
    n = material.name.lower()
    if 'blinking' in n or 'flashing' in n:
        return 'flash'
    s = shader(material)
    if s.inputs['Emission Strength'].default_value > .5:
        return 'glow'
    return 'gloss' if s.inputs['Roughness'].default_value < .36 and 'eye' not in n and 'iris' not in n and 'pupil' not in n else 'matt'


def base(material):
    # people and coat multiply this colour with a painted tint
    for n in material.node_tree.nodes:
        if n.type == 'MIX':
            return tuple([i for i in n.inputs if i.type == 'RGBA'][0].default_value[:3]), True
    return tuple(shader(material).inputs['Base Color'].default_value[:3]), False


def merged(name, objects, frame, budget=None, parent=None):
    "one mesh per kind of surface, relative to the matrix `frame`"
    inverse, parts = frame.inverted(), {}
    total = 0
    for o in objects:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total += len(me.loop_triangles)
        tint = me.color_attributes.get('Tint')
        m = inverse @ ev.matrix_world
        flip = m.determinant() < 0
        sharp = {e.key for e in me.edges if e.use_edge_sharp}
        for k, slot in enumerate(ev.material_slots):
            if not slot.material:
                continue
            kind, (color, tinted) = kind_of(slot.material), base(slot.material)
            verts, faces, smooth, colors, sharps = parts.setdefault(kind, ([], [], [], [], set()))
            seen = {}
            for p in me.polygons:
                if min(p.material_index, len(ev.material_slots) - 1) != k:
                    continue
                f = []
                for i in p.vertices:
                    if i not in seen:
                        seen[i] = len(verts)
                        verts.append(m @ me.vertices[i].co)
                    f.append(seen[i])
                    c = tint.data[i].color if tinted and tint else (1, 1, 1)
                f = f[::-1] if flip else f
                faces.append(f)
                smooth.append(p.use_smooth)
                order = list(p.vertices)[::-1] if flip else p.vertices
                colors += [tuple(color[j] * (tint.data[i].color[j] if tinted and tint else 1) for j in range(3)) for i in order]
            sharps |= {tuple(sorted((seen[a], seen[b]))) for a, b in sharp if a in seen and b in seen}
        ev.to_mesh_clear()
    out = []
    for kind, (verts, faces, smooth, colors, sharps) in parts.items():
        me = bpy.data.meshes.new(f'{name}-{kind}')
        me.from_pydata(verts, [], faces)
        me.materials.append(runtime[kind])
        me.polygons.foreach_set('use_smooth', smooth)
        for e in me.edges:
            e.use_edge_sharp = tuple(sorted(e.vertices)) in sharps
        layer = me.color_attributes.new(name='Color', type='BYTE_COLOR', domain='CORNER')
        layer.data.foreach_set('color', [x for c in colors for x in (*c, 1)])
        me.color_attributes.active_color = layer
        o = bpy.data.objects.new(f'{name}-{kind}', me)
        export.collection.objects.link(o)
        o.parent = parent
        if budget and total > budget:
            d = o.modifiers.new('Budget', 'DECIMATE')
            d.ratio = budget / total
        out.append(o)
    print(name, total, '->', min(total, budget or total), sorted(parts))
    return out


def node(name, matrix=None, parent=None, **extras):
    o = bpy.data.objects.new(name, None)
    export.collection.objects.link(o)
    o.parent = parent
    if matrix is not None:
        o.matrix_local = matrix
    for k, v in extras.items():
        o[k] = v
    return o


def slug(name):
    return name.split('.')[0].lower().replace(' (volksfest only)', '').replace(' ', '-').replace('ê', 'e')


def meshes(root):
    return [o for o in root.children_recursive if o.type == 'MESH']


def standing(matrix):
    "the spot below a figure, keeping its turn"
    return Matrix.Translation((matrix.translation.x, matrix.translation.y, 0)) @ matrix.to_quaternion().to_matrix().to_4x4()


def figure(name, root, drop=0.):
    n = node(name)
    frame = standing(root.matrix_world) @ Matrix.Translation((0, 0, drop))
    for level, budget in (('near', NEAR), ('far', FAR)):
        merged(f'{name}-{level}', meshes(root), frame, budget, node(f'{name}-{level}', parent=n))


objects = source.objects
if which == 'tunnel':
    for name in ('Tunnel estate', 'Patrol car'):
        r = next(o for o in objects if o.type == 'EMPTY' and o.name.split('.')[0] == name)
        n = node(slug(name))
        wheels = [o for o in meshes(r) if 'Wheel' in o.name]
        frame = Matrix.Translation((r.location.x, r.location.y, 0))
        merged(slug(name) + '-body', [o for o in meshes(r) if o not in wheels], frame, parent=n)
        merged(slug(name) + '-wheels', wheels, frame, parent=n)
    for k in 'AB':
        r = next(o for o in objects if o.type == 'ARMATURE' and o.name.startswith('Officer ' + k))
        figure('officer-' + k.lower(), r, -.13)
    cone = next(o for o in objects if o.name.startswith('Traffic cone 1'))
    merged('cone', [cone], cone.matrix_world, parent=node('cone'))
elif which == 'horse':
    c = {x.name.split('.')[0]: x for x in source.collection.children}
    n = node('horse')
    for level, budget in (('near', 24000), ('far', 3000)):
        merged(f'horse-{level}', [o for o in c['Horse'].objects if o.type == 'MESH'], Matrix(), budget, node(f'horse-{level}', parent=n))
    n = node('rider')
    for level, budget in (('near', NEAR), ('far', FAR)):
        merged(f'rider-{level}', [o for o in c['Rider'].objects if o.type == 'MESH'], Matrix(), budget, node(f'rider-{level}', parent=n))
    figure('rider-on-foot', next(o for o in c['Rider on foot'].objects if o.type == 'ARMATURE'))
elif which == 'fans':
    seated = 0
    for r in [o for o in objects if o.type == 'ARMATURE']:
        if r.name.startswith('Seated'):
            n = node(slug(r.name), seat=.435)
            for level, budget in (('near', NEAR), ('far', FAR)):
                merged(f'{slug(r.name)}-{level}', meshes(r), standing(r.matrix_world), budget, node(f'{slug(r.name)}-{level}', parent=n))
        else:
            figure(slug(r.name), r)
    # The stadium's lamps once more, a little larger, so that they can shine on their own.
    data = json.loads(gzip.open(ROOT / 'public/data/scenery/mhparena.json.gz').read())['mhpArena']
    LAMP = 0xdbded1
    corners = [data['triangles'][i:i + 3] for i in range(0, len(data['triangles']), 4) if data['triangles'][i + 3] == LAMP]
    point = lambda i: Vector((data['mm'][3 * i], -data['mm'][3 * i + 2], data['mm'][3 * i + 1])) / 1000
    bm = bmesh.new()
    for c in corners:
        bm.faces.new([bm.verts.new(point(i)) for i in c])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002)
    seen = set()
    for v in list(bm.verts):
        if v in seen:
            continue
        lamp, todo = [], [v]
        while todo:
            w = todo.pop()
            if w in seen:
                continue
            seen.add(w)
            lamp.append(w)
            todo += [e.other_vert(w) for e in w.link_edges]
        middle = sum((w.co for w in lamp), Vector()) / len(lamp)
        for w in lamp:
            w.co = middle + (w.co - middle) * 1.08
    me = bpy.data.meshes.new('floodlights')
    bm.to_mesh(me)
    me.materials.append(runtime['glow'])
    layer = me.color_attributes.new(name='Color', type='BYTE_COLOR', domain='CORNER')
    layer.data.foreach_set('color', [1, .97, .88, 1] * len(me.loops))
    lamps = bpy.data.objects.new('floodlights-glow', me)
    export.collection.objects.link(lamps)
    lamps.parent = node('floodlights')
else:
    root = next(o for o in objects if o.name.startswith('Wasen fairground') and o.type == 'EMPTY')
    top = node('wasen-fairground', track=list(root['coaster track']), trackUp=list(root['coaster up']))
    turn = root.matrix_world.inverted()
    for g in [o for o in root.children if o.type == 'EMPTY']:
        name = slug(g.name)
        local = turn @ g.matrix_world
        n = node(name, local, top)
        still, moving = [], []
        for o in g.children:
            (moving if 'motion' in o or 'shown' in o else still).append(o)
        if name == 'stalls':  # seven kinds, many copies
            kinds = {}
            for o in still:
                kinds.setdefault(o.data.name, []).append(o)
            for i, (_, copies) in enumerate(kinds.items()):
                k = node(f'stall-{i}', parent=n, spots=[round(v, 3) for o in copies for v in (o.location.x, o.location.y, o.rotation_euler.z)])
                merged(f'stall-{i}', [copies[0]], copies[0].matrix_world, parent=k)
            continue
        if still:
            merged(name + '-still', still, g.matrix_world, parent=n)
        for o in moving:
            part = slug(o.name)
            p = node(part, o.matrix_basis, n)
            merged(part, [o], o.matrix_world, parent=p)
            cabins = {}
            for cabin in o.children:
                cabins.setdefault(cabin.data.name, []).append(cabin)
            for i, copies in enumerate(cabins.values()):
                k = node(f'cabin-{i}', parent=p, spots=[round(v, 3) for cabin in copies for v in cabin.location])
                merged(f'cabin-{i}', [copies[0]], copies[0].matrix_world, parent=k)

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'egg.glb'
    with bpy.context.temp_override(scene=export, view_layer=export.view_layers[0]):
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_apply=True, export_lights=False,
                                 export_texcoords=False, export_extras=True, export_vertex_color='ACTIVE')
    data = bytearray(path.read_bytes())

# Drop invisible float precision so the gzip stays small.
length = struct.unpack_from('<I', data, 12)[0]
doc, start = json.loads(data[20:20 + length]), 28 + length
tris = 0
for mesh in doc['meshes']:
    for primitive in mesh['primitives']:
        tris += doc['accessors'][primitive['indices']]['count'] // 3
        for name, scale in (('POSITION', 2048), ('NORMAL', 128)):
            accessor = doc['accessors'][primitive['attributes'][name]]
            view = doc['bufferViews'][accessor['bufferView']]
            values = np.frombuffer(data, '<f4', accessor['count'] * 3, start + view.get('byteOffset', 0) + accessor.get('byteOffset', 0))
            values[:] = np.round(values * scale) / scale
out = ROOT / 'public/data/easter-eggs' / f'{which}.glb.gz'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(gzip.compress(bytes(data), compresslevel=9, mtime=0))
print('EXPORTED', out.name, out.stat().st_size, 'bytes', tris, 'triangles', len(doc['nodes']), 'nodes')
