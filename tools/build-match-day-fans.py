"""Football fans in red and white for match days: on the platforms, on the way and seated in the tram.

Invented adults from the people kit. No club crest, sponsor or player name; only the colours and the city's name.
Every fan is an own armature facing -Y (glTF +Z) with the origin on the ground.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parent))
from easter_egg_stage import Stage, load, triangles

kit = load('build-people-kit')
kit.C.update(fanred=(.52, .012, .022), fanwhite=(.74, .73, .71))
kit.POSES.update(
    # both arms up, a scarf stretched between the hands
    scarf_up={'upper_arm.L': (-158, 8, 0), 'forearm.L': (-14, 0, 0), 'upper_arm.R': (-158, 8, 0), 'forearm.R': (-14, 0, 0), 'head': (-8, 0, 0), 'chest': (-3, 0, 0), 'thigh.L': (-4, -4, 0), 'shin.L': (6, 0, 0), 'thigh.R': (2, -5, 0), 'shin.R': (4, 0, 0)},
    cheer={'upper_arm.L': (-150, 2, 0), 'forearm.L': (-32, 0, 0), 'upper_arm.R': (-10, 12, 0), 'forearm.R': (-30, 0, -14), 'head': (-6, 0, 8), 'thigh.L': (-7, -4, 0), 'shin.L': (12, 0, 0), 'foot.L': (-4, 0, 0)},
    flag={'upper_arm.R': (-58, 12, 0), 'forearm.R': (-52, 0, -16), 'upper_arm.L': (-30, 12, 0), 'forearm.L': (-62, 0, -40), 'head': (-4, 0, -10), 'thigh.L': (-10, -4, 0), 'shin.L': (10, 0, 0), 'thigh.R': (8, -4, 0), 'shin.R': (5, 0, 0)})


def red():
    return kit.mat('Fan red', kit.C['fanred'], .8, tint=False)


def white():
    return kit.mat('Fan white', kit.C['fanwhite'], .8, tint=False)


def chest_band(arm, sex):
    "a red band across the white shirt, cut into the cloth so its edges stay straight"
    o = next(c for c in arm.children if 'T-shirt' in c.name)
    b = kit.BODY[sex]
    z0, z1 = b['chest'] - .075, b['chest'] + .025
    me = o.data = o.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    for z in (z0, z1):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-5)
    me.materials.append(red())
    k = len(me.materials) - 1
    for f in bm.faces:
        c = f.calc_center_median()
        if z0 < c.z < z1 and abs(c.x) < b['sh'] + .035:
            f.material_index = k
    bm.to_mesh(me)
    bm.free()


def trim_neck(arm, sex):
    "the bare neck reaches below the collar at the back and would show through a thin shirt"
    o = next(c for c in arm.children if ' · Head' in c.name or 'head' == c.name.split(' · ')[-1].lower())
    me = o.data = o.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    low = kit.BODY[sex]['neck'] - .012
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > .01 and f.calc_center_median().z < low], context='FACES')
    bm.to_mesh(me)
    bm.free()


def striped(arm):
    "red and white blocks along a knitted scarf"
    for o in arm.children:
        if 'Scarf' not in o.name:
            continue
        me = o.data = o.data.copy()
        me.materials.append(white())
        k = len(me.materials) - 1
        top = max(v.co.z for v in me.vertices)
        for p in me.polygons:
            c = p.center
            t = (top - c.z) / .062 if c.z < top - .13 else math.atan2(c.x, -c.y) / .42 + 20
            if int(math.floor(t)) % 2:
                p.material_index = k


def held_scarf(arm, col, text='STUTTGART'):
    "a scarf stretched between both raised hands, lettering to the front"
    bpy.context.view_layer.update()
    inv = arm.matrix_world.inverted()
    l, r = (arm.pose.bones['hand.' + s].matrix @ V((0, .06, 0)) for s in 'LR')
    n, w, vs, fs, mi = 36, .175, [], [], []
    over = .30
    a, b = r + (r - l).normalized() * over, l + (l - r).normalized() * over  # from the viewer's left to right
    def at(t, h, off=0.):
        p = a.lerp(b, t)
        e = min(t, 1 - t)
        droop = -.30 * max(0, .09 - e) - .045 * math.sin(math.pi * min(1, max(0, (t - .2) / .6)))
        return V((p.x, p.y - .035 - off + .012 * math.sin(t * 17), p.z + droop + h))
    for i in range(n + 1):
        for j, h in enumerate((-w / 2, -w / 2 + .035, w / 2 - .035, w / 2)):
            vs.append(at(i / n, h))
    for i in range(n):
        for j in range(3):
            fs.append((i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1))
            mi.append(0 if j == 1 and 5 <= i < n - 5 else (1 if j != 1 else (i % 2)))
    me = bpy.data.meshes.new(arm.name + ' · Held scarf')
    me.from_pydata([tuple(v) for v in vs], [], fs)
    for m in (red(), white()):
        me.materials.append(m)
    me.polygons.foreach_set('material_index', mi)
    me.polygons.foreach_set('use_smooth', [True] * len(fs))
    o = bpy.data.objects.new(me.name, me)
    c = bpy.data.curves.new(text, 'FONT')
    c.body, c.size, c.align_x, c.align_y, c.offset, c.resolution_u = text, .098, 'CENTER', 'CENTER', .003, 2
    f = bpy.data.objects.new(text, c)
    bpy.context.scene.collection.objects.link(f)
    t = bpy.data.meshes.new_from_object(f.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(f)
    L = (b - a).length
    for v in t.vertices:
        v.co = at(.5 + v.co.x / L, v.co.y - .004, .006)
    t.materials.clear()
    t.materials.append(white())
    t.name = arm.name + ' · Scarf lettering'
    for x in (o, bpy.data.objects.new(t.name, t)):
        col.objects.link(x)
        x.parent = arm


def big_flag(arm, col):
    "a waving flag, red over white, on a pole held in both hands"
    bpy.context.view_layer.update()
    h = arm.pose.bones['hand.R'].matrix @ V((0, .05, 0))
    d = V((.16, -.10, 1)).normalized()
    foot, top = h - d * .55, h + d * 2.35
    side = d.cross(V((0, 0, 1))).normalized()
    up = side.cross(d)
    n, vs = 8, []
    for p, r in ((foot, .016), (top, .013)):
        vs += [p + (side * math.cos(2 * math.pi * j / n) + up * math.sin(2 * math.pi * j / n)) * r for j in range(n)]
    pole = bpy.data.meshes.new(arm.name + ' · Flag pole')
    pole.from_pydata([tuple(v) for v in vs], [], [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(range(n, 2 * n))])
    pole.materials.append(kit.mat('Flag pole', (.55, .56, .57), .4, .3, tint=False))
    W, H, a, b = 1.75, 1.15, 22, 10
    out = V((1, .18, 0)).normalized()
    vs = []
    for i in range(a + 1):
        t = i / a
        for j in range(b + 1):
            s = j / b
            w = .13 * t ** .7 * math.sin(t * 8.5 + s * 1.6)
            vs.append(tuple(top - d * (H * (1 - s)) + out * (W * t * .96) + V((0, w, -.20 * t * t - .05 * t * math.sin(s * 3)))))
    cloth = bpy.data.meshes.new(arm.name + ' · Flag')
    cloth.from_pydata(vs, [], [(i * (b + 1) + j, (i + 1) * (b + 1) + j, (i + 1) * (b + 1) + j + 1, i * (b + 1) + j + 1) for i in range(a) for j in range(b)])
    for m in (white(), red()):
        cloth.materials.append(m)
    cloth.polygons.foreach_set('material_index', [int(j >= b // 2) for i in range(a) for j in range(b)])
    cloth.polygons.foreach_set('use_smooth', [True] * len(cloth.polygons))
    for me in (pole, cloth):
        o = bpy.data.objects.new(me.name, me)
        col.objects.link(o)
        o.parent = arm


R, W = 'fanred', 'fanwhite'
FANS = [
    # name, sex, head, hair, clothes, extras, pose, build, height, beard, look, jersey
    ('Fan with raised scarf', 'm', 'm_young', 'crop', ['tee', 'jeans', 'sneakers'], [], 'scarf_up', 0, 1.02, None, dict(skin='fair', haircol='brown', iris='blue', Top=W, Bottom='denim', Shoe='white'), 1),
    ('Fan in jersey', 'f', 'f_young', 'ponytail', ['tee', 'jeans', 'sneakers'], ['scarf'], 'stand', 0, 1.0, None, dict(skin='tan', haircol='dark', iris='brown', Top=W, Bottom='washed', Shoe='white', Scarf=R), 1),
    ('Fan with flag', 'm', 'm_adult', 'curly', ['hoodie', 'jeans', 'sneakers'], ['scarf'], 'flag', .15, 1.03, 'goatee', dict(skin='brown', haircol='black', iris='brown', Top=R, Bottom='black', Shoe='grey', Scarf=R), 0),
    ('Cheering fan', 'f', 'f_adult2', 'wavy', ['sweater', 'bomber', 'jeans', 'boots'], ['scarf'], 'cheer', 0, 1.0, None, dict(skin='porcelain', haircol='copper', iris='green', Top=W, Outer=R, Bottom='denim', Shoe='brown', Scarf=R), 0),
    ('Older fan', 'm', 'm_senior', None, ['sweater', 'coat', 'chinos', 'leather'], ['scarf', 'hat:beanie', 'worn:glasses'], 'hold', .4, .98, 'moustache', dict(skin='fair', haircol='grey', iris='grey', Top=W, Outer='charcoal', Bottom='grey', Shoe='black', Scarf=R, Headwear=R), 0),
    ('Walking fan', 'f', 'f_adult', 'afro', ['tee', 'leggings', 'sneakers'], ['scarf'], 'walk', 0, 1.01, None, dict(skin='deep', haircol='black', iris='brown', Top=W, Bottom='black', Shoe='red', Scarf=R), 1),
    ('Fan with cap', 'm', 'm_adult2', None, ['tee', 'shorts', 'sneakers'], ['hat:cap'], 'walk', .7, 1.0, 'full', dict(skin='olive', haircol='dark', iris='brown', Top=W, Bottom='navy', Shoe='grey', Headwear=R), 1),
    ('Fan with phone', 'm', 'm_young', 'quiff', ['hoodie', 'puffer', 'jeans', 'sneakers'], ['scarf', 'phone'], 'phone', 0, 1.0, None, dict(skin='porcelain', haircol='blond', iris='blue', Top=W, Outer=R, Bottom='washed', Shoe='white', Scarf=R, gloss=1), 0),
]
SEATED = [
    ('Seated fan A', 'm', 'm_adult', 'side-part', ['tee', 'jeans', 'sneakers'], ['scarf'], 'sit', .2, 1.0, None, dict(skin='fair', haircol='brown', iris='blue', Top=W, Bottom='denim', Shoe='white', Scarf=R), 1),
    ('Seated fan B', 'f', 'f_young', 'bob', ['tee', 'jeans', 'sneakers'], ['scarf'], 'sit', 0, 1.0, None, dict(skin='olive', haircol='black', iris='brown', Top=W, Bottom='black', Shoe='red', Scarf=R), 1),
]


def fan(row, at, turn, col, drop=0.):
    name, sex, head, hair, wear, extra, pose, build, height, beard, look, jersey = row
    a = kit.person(name, sex, head, hair, wear, look, pose, at, turn, build, height, extra, beard, col, drop)
    if jersey:
        chest_band(a, sex)
        trim_neck(a, sex)
    striped(a)
    if pose == 'scarf_up':
        held_scarf(a, col)
    if pose == 'flag':
        big_flag(a, col)
    return a


if __name__ in ('__main__', 'egg'):
    with Stage('Match-day fans') as stage:
        standing, seated = stage.collection('Match-day fans'), stage.collection('Match-day fans seated')
        spots = [(-.55, -.55, 0), (.75, -.60, .15), (1.9, .70, -.1), (-1.75, -.10, .25), (3.0, -.35, -.3), (-3.0, .15, .3), (-2.55, 1.35, .2), (.15, 1.15, -.15)]
        for row, (x, y, t) in zip(FANS, spots):
            fan(row, (x, y), t, standing)
        for i, row in enumerate(SEATED):
            fan(row, (4.6 + i * .66, 0), 0, seated, (kit.BODY[row[1]]['hip'] - .105) * row[8] - .435)
        props = stage.collection('Presentation only · platform')
        for name, x0, x1, y0, y1, z0, z1, c in (('Floor', -30, 30, -30, 30, -.1, 0, (.30, .31, .32)), ('Bench', 4.25, 5.6, -.25, .26, .39, .435, (.10, .13, .16)), ('Bench back', 4.25, 5.6, .27, .31, .56, .92, (.10, .13, .16))):
            me = bpy.data.meshes.new(name)
            me.from_pydata([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            me.materials.append(kit.mat('Stage ' + name.split()[0], c, .8, tint=False))
            props.objects.link(bpy.data.objects.new(name, me))
        stage.studio([('fans 1 everyone', (.6, -9.6, 1.9), (.9, .3, 1.35), 42), ('fans 2 middle', (.2, -4.6, 1.7), (.1, 0, 1.4), 40), ('fans 3 from behind', (-2.5, 6.8, 2.1), (.4, 0, 1.2), 38), ('fans 4 seated', (4.6, -3.2, 1.4), (4.9, 0, .8), 42)],
                     lights=[((-5, -7, 7), 1500, 4, (0, 0, 1)), ((7, -4, 4), 700, 4, (0, 0, 1)), ((0, 6, 7), 800, 5, (0, 0, 1))])
        print('triangles', triangles(stage.scene))
