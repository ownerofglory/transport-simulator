"""Export the people kit as one GLB: every part with a near and a far version.

blender -b blender/traffic/people-kit.blend --python tools/export-people-kit.py

The app merges parts into one skinned mesh per person (src/world/traffic/peopleKit.ts), so the
GLB carries raw attributes instead of ready-made materials and skins:
COLOR_0 = vertex tint plus the recolourable slot in alpha, JOINTS_0 = index into BONES,
_HEAVY/_FIT/_TUCK = offsets for the fuller build, layering over or under a jacket, and tucking in.
"""
import gzip
import json
import math
import struct
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/vehicles/people-kit.glb.gz'
BONES = ['body', 'head', *(f'{b}{s}' for b in ('arm', 'elbow', 'hand', 'thigh', 'shin', 'foot', 'drape') for s in 'LR'), 'cane']
JOINT = {'hips': 'body', 'spine': 'body', 'chest': 'body', 'head': 'head', 'upper_arm': 'arm', 'forearm': 'elbow',
         'hand': 'hand', 'thigh': 'thigh', 'shin': 'shin', 'foot': 'foot'}
SLOTS = ['Skin', 'Hair', 'Eye white', 'Iris', 'Pupil', 'Top', 'Outer', 'Bottom', 'Shoe', 'Sole', 'Dark sole', 'Cord',
         'Belt', 'Stitching', 'Buttons', 'Zip', 'Frame', 'Bag', 'Scarf', 'Headwear']
TRIM = {'Stitching', 'Buttons', 'Zip', 'Cord'}
# Triangles near and far; far 0 leaves the part out.
BUDGET = {'Head': (3800, 420), 'Hair': (1100, 340), 'Eyes': (240, 0), 'Brows': (110, 0), 'Beard': (420, 90),
          'Beanie': (400, 60), 'Cap': (450, 70), 'Headscarf': (900, 130), 'Glasses': (320, 0), 'Headphones': (420, 50),
          'Hands': (1000, 60), 'Bare arms': (1300, 110), 'Bare legs': (800, 90), 'Sneakers': (900, 90),
          'Leather shoes': (850, 90), 'Ankle boots': (900, 90), 'Ballerinas': (700, 80), 'Backpack': (1000, 110),
          'Shoulder bag': (600, 70), 'Scarf': (600, 80), 'Phone': (80, 12), 'Walking stick': (60, 20),
          'Pencil skirt': (700, 150), 'Leggings': (900, 120)}
UPPER, LOWER = (1900, 250), (1300, 190)
LOWERS = {'Jeans', 'Chinos', 'Wide trousers', 'Shorts', 'Pleated skirt'}
LEGWEAR = LOWERS - {'Pleated skirt'} | {'Leggings', 'Bare legs'}
SKIRTS = {'Dress', 'Pleated skirt', 'Pencil skirt', 'Wool coat'}
POSITION_RANGE, OFFSET_RANGE = 2., .16


def slug(name):
    return name.lower().replace(' · ', '-').replace(' ', '-').replace('_', '-')


def app(v):
    """Blender (x, y back, z up) to glTF (x, y up, z forward)."""
    return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


def read(collection, attribute, width):
    values = np.empty(len(collection) * width)
    collection.foreach_get(attribute, values)
    return values.reshape(-1, width)


def openness(points, normals, tree):
    """Share of the outward hemisphere from which a face is not blocked by its own garment."""
    n = 28
    k = np.arange(n) + .5
    phi, r = k * math.pi * (3 - math.sqrt(5)), np.sqrt(k / n)
    disc = np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - r * r)], 1)
    result = np.empty(len(points))
    for i, (p, nrm) in enumerate(zip(points, normals)):
        z = Vector(nrm)
        x = z.orthogonal().normalized()
        y = z.cross(x)
        directions = disc @ np.array([x, y, z])
        origin = Vector(p) + z * .0015
        result[i] = sum(tree.ray_cast(origin, Vector(d), 1.5)[0] is None for d in directions) / n
    return result


def reduced(vertices, triangles, slots, target):
    mesh = bpy.data.meshes.new('part')
    mesh.from_pydata(vertices.tolist(), [], triangles.tolist())
    for _ in SLOTS:
        mesh.materials.append(None)
    mesh.polygons.foreach_set('material_index', slots.astype(np.int32))
    obj = bpy.data.objects.new('part', mesh)
    bpy.context.scene.collection.objects.link(obj)
    if len(triangles) > target:
        modifier = obj.modifiers.new('Reduce', 'DECIMATE')
        modifier.ratio = target / len(triangles)
    done = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    done.calc_loop_triangles()
    out = (read(done.vertices, 'co', 3), read(done.vertices, 'normal', 3), read(done.loop_triangles, 'vertices', 3).astype(int),
           read(done.loop_triangles, 'material_index', 1)[:, 0].astype(int))
    bpy.data.objects.remove(obj)
    return out


def weights_of(obj, name, frame):
    mesh = obj.data
    names = [g.name for g in obj.vertex_groups]
    W = np.zeros((len(mesh.vertices), len(BONES)))
    knee = frame['knee'][1]
    for v in mesh.vertices:
        for g in v.groups:
            bone, _, side = names[g.group].partition('.')
            if bone == 'neck':
                W[v.index, :2] += g.weight / 2
            elif name == 'Walking stick':
                W[v.index, BONES.index('cane')] += g.weight
            else:
                # Cloth hanging past the knee gets its own joint, so it can drop when the wearer sits.
                hang = min(1, max(0, (knee + .06 - v.co.z) / .12)) if name in SKIRTS and bone == 'thigh' else 0
                W[v.index, BONES.index(JOINT[bone] + side)] += g.weight * (1 - hang)
                if hang:
                    W[v.index, BONES.index('drape' + side)] += g.weight * hang
    if name in LEGWEAR:
        # Below the crotch each leg moves alone; shared weights would drag cloth between them.
        for v in mesh.vertices:
            alone = min(1, max(0, (frame['hip'][1] - .07 - v.co.z) / .07))
            for bone in ('thigh', 'shin'):
                left, right = (BONES.index(bone + side) for side in 'LR')
                own = W[v.index, left] + W[v.index, right]
                W[v.index, left] += (own * (v.co.x > 0) - W[v.index, left]) * alone
                W[v.index, right] = own - W[v.index, left]
    order = np.argsort(-W, 1)[:, :4]
    top = np.take_along_axis(W, order, 1)
    whole = np.floor(top / top.sum(1, keepdims=True) * 255)
    whole[:, 0] += 255 - whole.sum(1)
    order[whole == 0] = 0
    return order, whole


bpy.context.view_layer.update()
frames = {}
for rig in (o for o in bpy.data.objects if o.type == 'ARMATURE'):
    at = {b.name: [round(float(x), 5) for x in app(np.array(b.head_local))] for b in rig.data.bones}
    frames[rig['sex']] = {'hip': at['thigh.L'], 'knee': at['shin.L'], 'ankle': at['foot.L'], 'shoulder': at['upper_arm.L'],
                          'elbow': at['forearm.L'], 'wrist': at['hand.L'], 'head': at['head']}

sources = {}
for obj in bpy.data.objects:
    if obj.type == 'MESH' and obj.data.name.split('.')[0].endswith(('· men', '· women')):
        sources.setdefault(obj.data.name.split('.')[0], obj)

parts, total = [], [0, 0]
for full, obj in sorted(sources.items()):
    name, _, sex = full.rpartition(' · ')
    kind, sex = name.split(' · ')[0], 'f' if sex == 'women' else 'm'
    mesh = obj.data
    mesh.calc_loop_triangles()
    V, N = read(mesh.vertices, 'co', 3), read(mesh.vertices, 'normal', 3)
    T = read(mesh.loop_triangles, 'vertices', 3).astype(int)
    slot_ids = np.array([SLOTS.index(m.name[5:].split('.')[0]) for m in mesh.materials])
    S = slot_ids[read(mesh.loop_triangles, 'material_index', 1)[:, 0].astype(int)]
    tint = np.clip(read(mesh.color_attributes['Tint'].data, 'color', 4)[:, :3], 0, 1)
    joints, weights = weights_of(obj, kind, frames[sex])
    shapes = {k.name: read(k.data, 'co', 3) - V for k in mesh.shape_keys.key_blocks[1:]}
    offsets = [('_HEAVY', shapes['Build · heavier'])]
    fit = next((d for n, d in shapes.items() if n.startswith('Fit') and 'jacket' in n), None)
    # Only tops go under a jacket or into a skirt; jackets carry unused copies of those shapes.
    if fit is not None and SLOTS.index('Outer') not in S:
        offsets.append(('_FIT', fit))
        if 'Fit · tucked in' in shapes:
            offsets.append(('_TUCK', shapes['Fit · tucked in']))
    # Seams, buttons and cords are too thin to simplify, and must not count as hiding the cloth under them.
    fine = np.isin(S, [SLOTS.index(s) for s in TRIM])
    tree = BVHTree.FromPolygons(V.tolist(), T[~fine].tolist())
    seen = openness(V[T].mean(1), read(mesh.loop_triangles, 'normal', 3), tree)
    near_of = KDTree(len(V))
    for i, v in enumerate(V):
        near_of.insert(v, i)
    near_of.balance()
    budget = BUDGET.get(kind, LOWER if kind in LOWERS else UPPER)
    for level, target in enumerate(budget):
        if not target:
            continue
        keep = seen > (.3 if level else .04)
        if level:
            keep &= ~fine
        if kind in LEGWEAR:
            # An inner seam would be torn between the two legs.
            centre = V[T].mean(1)
            keep &= ~(fine & (centre[:, 2] < frames[sex]['hip'][1] - .06) & (np.abs(centre[:, 0]) < .035))
        if kind in ('Eyes', 'Phone', 'Walking stick', 'Glasses', 'Shoulder bag'):
            keep[:] = True
        v, n, t, s = reduced(V, T[keep & ~fine], S[keep & ~fine], target)
        if (keep & fine).any():
            t = np.concatenate([t, T[keep & fine] + len(v)])
            s = np.concatenate([s, S[keep & fine]])
            v, n = np.concatenate([v, V]), np.concatenate([n, N])
        t, s = t[np.argsort(s, kind='stable')], np.sort(s, kind='stable')
        # Everything but the position comes from the closest point of the full model facing the same way.
        source = np.zeros(len(v), int)
        for i in np.unique(t):
            p = v[i]
            close = near_of.find_n(p, 8)
            source[i] = next((j for _, j, _ in close if N[j] @ n[i] > .2), close[0][1])
        corners, index = np.unique(np.stack([t.ravel(), np.repeat(s, 3)], 1), axis=0, return_inverse=True)
        pick, src = corners[:, 0], source[corners[:, 0]]
        # A few coarse triangles would smear lips and eye shadow across a distant face.
        shade = np.tile(tint.mean(0), (len(src), 1)) if level and kind == 'Head' else tint[src]
        parts.append({
            'name': f"{slug(name)}-{sex}-{'far' if level else 'near'}", 'index': index.ravel(), 'POSITION': app(v[pick]), 'NORMAL': app(N[src]),
            'COLOR_0': np.concatenate([np.round(shade * 255), corners[:, 1:]], 1), 'JOINTS_0': joints[src], 'WEIGHTS_0': weights[src],
            **{k: app(d[src]) for k, d in offsets}})
        total[level] += len(t)

FORMAT = {'POSITION': ('<i2', 5122, 'VEC3', 8, 32767 / POSITION_RANGE, True), 'NORMAL': ('i1', 5120, 'VEC3', 4, 127, True),
          'COLOR_0': ('u1', 5121, 'VEC4', 4, 1, True), 'JOINTS_0': ('u1', 5121, 'VEC4', 4, 1, False),
          'WEIGHTS_0': ('u1', 5121, 'VEC4', 4, 1, True)}
OFFSET = ('i1', 5120, 'VEC3', 4, 127 / OFFSET_RANGE, True)
blob, views, accessors, meshes, nodes = bytearray(), [], [], [], []


def add(data, count, component, shape, normalized, stride=None, extra=None):
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), 'target': 34962 if stride else 34963,
                  **({'byteStride': stride} if stride else {})})
    blob.extend(data + b'\0' * (-len(data) % 4))
    accessors.append({'bufferView': len(views) - 1, 'componentType': component, 'count': count, 'type': shape,
                      **({'normalized': True} if normalized else {}), **(extra or {})})
    return len(accessors) - 1


for part in parts:
    attributes = {}
    for key, values in part.items():
        if key in ('name', 'index'):
            continue
        dtype, component, shape, stride, scale, normalized = FORMAT.get(key, OFFSET)
        scaled = np.round(values * scale)
        limits = np.iinfo(dtype)
        assert scaled.min() >= limits.min and scaled.max() <= limits.max, (part['name'], key, np.abs(values).max())
        padded = np.zeros((len(values), stride // np.dtype(dtype).itemsize), dtype)
        padded[:, :values.shape[1]] = scaled
        extra = {'min': scaled.min(0).astype(int).tolist(), 'max': scaled.max(0).astype(int).tolist()} if key == 'POSITION' else None
        attributes[key] = add(padded.tobytes(), len(values), component, shape, normalized, stride, extra)
    indices = add(part['index'].astype('<u2').tobytes(), len(part['index']), 5123, 'SCALAR', False)
    meshes.append({'name': part['name'], 'primitives': [{'attributes': attributes, 'indices': indices}]})
    nodes.append({'name': part['name'], 'mesh': len(meshes) - 1, 'scale': [POSITION_RANGE] * 3})
nodes.append({'name': 'people-kit', 'extras': {'frames': frames, 'slots': SLOTS, 'bones': BONES, 'offsetRangeM': OFFSET_RANGE}})
doc = {'asset': {'version': '2.0', 'generator': 'export-people-kit.py'}, 'extensionsUsed': ['KHR_mesh_quantization'],
       'extensionsRequired': ['KHR_mesh_quantization'], 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes,
       'meshes': meshes, 'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
head = json.dumps(doc, separators=(',', ':'), ensure_ascii=False).encode()
head += b' ' * (-len(head) % 4)
glb = struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)) + struct.pack('<I4s', len(head), b'JSON') + head
glb += struct.pack('<I4s', len(blob), b'BIN\0') + blob
OUT.write_bytes(gzip.compress(glb, compresslevel=9, mtime=0))
print('EXPORT', len(sources), 'parts, triangles near/far', total, 'raw', len(glb), 'gzip', OUT.stat().st_size)
print('EXPORT', json.dumps(frames))
print('EXPORT', ' '.join(p['name'] for p in parts if p['name'].endswith('near')))
