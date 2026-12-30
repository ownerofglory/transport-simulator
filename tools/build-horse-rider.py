"""The horse from Fellbach that wanted to take the Stadtbahn, and its rider with the wide hat.

The rider is an invented person made from the people kit. Horse and rider are separate collections, so the horse
can also stand on its own. Origin on the ground below the saddle, facing -Y (glTF +Z).
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parent))
from easter_egg_stage import Stage, load, triangles

kit = load('build-people-kit')
sm, smax, ss, ell, cap, path = kit.sm, kit.smax, kit.ss, kit.ell, kit.cap, kit.path
SEAT = 1.565  # top of the saddle


def squeezed(P, k):
    "coordinates in which an oval cross-section looks round"
    return (P[0] * k, P[1], P[2])


def neck_head(P):
    n = path(squeezed(P, 1.55), [(0, .50, 1.20), (0, .72, 1.46), (0, .90, 1.68), (0, 1.01, 1.84)], [.27, .215, .165, .125])
    h = path(squeezed(P, 1.22), [(0, 1.03, 1.83), (0, 1.13, 1.735), (0, 1.27, 1.585), (0, 1.385, 1.465)], [.115, .122, .083, .068])
    h = sm(h, ell(P, (.045, 1.085, 1.70), (.045, .085, .085)), .04)              # cheek
    h = sm(h, ell(P, (.062, 1.135, 1.815), (.030, .045, .026)), .03)             # brow
    h = sm(h, ell(P, (0, 1.395, 1.425), (.050, .050, .042)), .03)                # lips
    h = smax(h, -ell(P, (.047, 1.443, 1.492), (.014, .020, .016)), .012)         # nostrils
    along, off = (P[1] - 1.385) * .69 - (P[2] - 1.465) * .72, (P[1] - 1.385) * .72 + (P[2] - 1.465) * .69 + .026
    h = smax(h, -np.maximum(np.abs(off) - .0045, -.085 - along), .008)           # mouth
    ear = cap(P, (.052, 1.005, 1.925), (.068, 1.015, 2.055), .032, .006, 1.5)
    ear = smax(ear, -cap(P, (.062, 1.040, 1.955), (.074, 1.036, 2.03), .019, .006), .008)
    return sm(sm(n, h, .05), ear, .015)


def trunk(P):
    d = ell(P, (0, .02, 1.155), (.285, .66, .325))
    d = sm(d, ell(P, (0, -.55, 1.215), (.255, .37, .30)), .10)                   # croup
    d = sm(d, ell(P, (.125, -.56, 1.06), (.145, .27, .33)), .09)                 # thigh
    d = sm(d, ell(P, (0, .54, 1.10), (.205, .235, .29)), .10)                    # breast
    d = sm(d, ell(P, (.135, .44, 1.13), (.095, .20, .33)), .07)                  # shoulder
    return sm(d, path(P, [(0, .50, 1.44), (0, .30, 1.465), (0, .02, 1.40)], [.06, .062, .05]), .10)  # withers


def legs(P, x):
    left = x > 0
    f = np.where(left, .03, -.02)                                                # not quite square
    Q = (P[0], P[1] - f, P[2])
    front = path(Q, [(.135, .42, .95), (.135, .435, .70), (.132, .445, .50), (.132, .435, .30), (.132, .43, .165), (.132, .475, .085)], [.105, .070, .050, .034, .039, .036])
    front = sm(front, ell(Q, (.132, .452, .50), (.047, .050, .062)), .03)
    f = np.where(left, -.03, .10)
    Q = (P[0], P[1] - f * ss(1.0, .5, P[2]), P[2])
    back = path(Q, [(.145, -.50, 1.00), (.150, -.60, .76), (.142, -.765, .565), (.140, -.745, .34), (.140, -.735, .165), (.140, -.69, .085)], [.16, .088, .054, .037, .041, .037])
    back = sm(back, ell(Q, (.142, -.785, .575), (.040, .048, .060)), .03)
    return front, back


def hooves(P, x):
    left = x > 0
    out = None
    for c, f in ((.483, np.where(left, .03, -.02)), (-.682, np.where(left, -.03, .10))):
        Q = (P[0] - (.132 if c > 0 else .140), P[1] - f - c, P[2])
        r = .064 - .20 * np.clip(Q[2], 0, .1)
        d = np.maximum(np.maximum(np.sqrt(Q[0] ** 2 + (Q[1] * .90 + .30 * (Q[2] - .03)) ** 2) - r, Q[2] - .088), -Q[2])
        out = d if out is None else np.minimum(out, d)
    return out


def body(P, x):
    front, back = legs(P, x)
    return sm(sm(sm(trunk(P), neck_head(P), .09), front, .05), back, .06)


def hair(P, x):
    wave = .006 * np.sin(P[1] * 95 + 9 * P[2] + 4 * np.sin(P[2] * 17)) + .004 * np.sin(P[1] * 210 + P[2] * 31)
    # the mane falls to the right; its top edge follows the crest
    t = np.clip((P[2] - 1.42) / (1.93 - 1.42), 0, 1)
    crest = .43 + .50 * t ** .85
    drop = np.clip(crest - P[1], -.05, .1)
    X = (x + .055 + .045 * (1 - t), P[1], P[2])
    m = np.sqrt((np.maximum(np.abs(X[0]) - .042, 0)) ** 2 + (np.maximum(np.abs(P[1] - crest - .055) - .085, 0)) ** 2) - .012 + wave
    m = np.maximum(np.maximum(m, 1.44 - P[2] + .05 * np.sin(P[1] * 60)), P[2] - 1.955)
    m = np.maximum(m, -(neck_head(P) + .012))
    fore = path((x, P[1], P[2]), [(0, 1.04, 1.955), (0, 1.115, 1.90), (.008, 1.175, 1.80)], [.030, .034, .010]) + wave * .6
    tail = path((x, P[1], P[2]), [(0, -.86, 1.385), (0, -.97, 1.27), (.01, -1.02, 1.0), (.02, -1.00, .70), (.02, -.97, .42)], [.034, .052, .078, .082, .018])
    tail = tail + .010 * np.sin(np.arctan2(x, P[1] + 1.0) * 13 + P[2] * 9)
    return np.minimum(np.minimum(m, fore), tail)


def saddle_blanket(P, x):
    d = np.abs(trunk(P) - .018) - .010
    return np.maximum(np.maximum(d, np.abs(P[1] + .03) - .36), 1.17 - P[2] + .0)


def saddle(P, x):
    t = trunk(P)
    skirt = np.maximum(np.maximum(np.abs(t - .040) - .013, np.abs(P[1] + .02) - .27), 1.23 - P[2])
    seat = np.maximum(np.maximum(np.abs(t - .062) - .030, np.abs(P[1] + .02) - .22), np.maximum(P[0] - .17, 1.3 - P[2]))
    cantle = ell(P, (0, -.245, 1.545), (.165, .040, .085))
    fork = ell(P, (0, .205, 1.535), (.125, .050, .075))
    horn = np.minimum(cap(P, (0, .215, 1.58), (0, .240, 1.655), .020, .017), ell(P, (0, .245, 1.668), (.034, .038, .014)))
    fender = np.maximum(np.maximum(np.abs(trunk(P) - .058) - .009, np.abs(P[1] - .06 - .25 * (1.2 - P[2])) - .075), np.maximum(P[2] - 1.42, .93 - P[2]))
    cinch = np.maximum(np.maximum(np.abs(t - .010) - .008, np.abs(P[1] - .13) - .045), P[2] - 1.25)
    return np.minimum(np.minimum(sm(sm(sm(skirt, seat, .02), cantle, .03), fork, .03), horn), np.minimum(fender, cinch))


def bridle(P, x):
    s = np.abs(neck_head(P) - .004) - .0045
    band = lambda a, b, w: np.abs((P[1] - a[0]) * b[0] + (P[2] - a[1]) * b[1]) - w
    nose = np.maximum(band((1.285, 1.60), (.70, -.71), .011), 1.45 - P[2])
    brow = np.maximum(band((1.10, 1.875), (.55, -.83), .010), 1.05 - P[1])
    poll = np.maximum(band((1.020, 1.90), (.96, .28), .011), 1.70 - P[2])
    cheek = np.maximum(np.maximum(band((1.175, 1.70), (.80, .60), .009), .055 - P[0]), np.maximum(P[2] - 1.87, 1.52 - P[2]))
    return np.maximum(s, np.minimum(np.minimum(nose, brow), np.minimum(poll, cheek)))


def coat_tint(V, N):
    "chestnut with a blaze, dark knees and two white socks"
    x, f, z = V[:, 0], -V[:, 1], V[:, 2]
    n = np.ones((len(V), 3)) * (1 + .10 * np.sin(f * 7 + z * 5)[:, None])
    n *= (.72 + .28 * ss(.85, 1.25, z))[:, None]
    dark = ss(.62, .40, z) * .55
    n *= (1 - dark)[:, None]
    white = np.zeros(len(V))
    white = np.maximum(white, ((x > 0) & (f < 0)) * ss(.36, .31, z))
    white = np.maximum(white, ((x < 0) & (f > 0)) * ss(.27, .22, z))
    face = np.where((f > 1.05) & (N[:, 2] - N[:, 1] > .75), ss(.034, .020, np.abs(x) + .010 * np.sin(z * 40)), 0)
    white = np.maximum(white, face * ss(1.93, 1.87, z))
    white = np.maximum(white, 0)
    muzzle = ss(1.36, 1.43, f) * .75 * (1 - face)
    n *= (1 - muzzle)[:, None]
    return n * np.array(COAT) / np.array(WHITE) * (1 - white[:, None]) + white[:, None]


COAT = (.205, .082, .032)
WHITE = (.72, .68, .62)  # the material; tints below 1 darken it to the coat colour


def solid(name, field, lo, hi, vox, material, tris, tint=None, smooth=1):
    p, q = kit.carve(field, lo, hi, vox)
    o = kit.finish(name, p, q, (name,), None, tint, tris, smooth)
    o.data.materials.clear()
    o.data.materials.append(material)
    return o


def tube(name, pts, r, material, n=6):
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = '3D', r, 1, n
    s = c.splines.new('NURBS')
    s.points.add(len(pts) - 1)
    for a, p in zip(s.points, pts):
        a.co = (*p, 1)
    s.use_endpoint_u, s.order_u = True, 3
    o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.materials.clear()
    me.materials.append(material)
    bpy.data.objects.remove(o)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def cowboy_hat(kind):
    if kind != 'cowboy':
        return PLAIN(kind)
    def f(P, x):
        z = P[2] - .034 - .55 * np.abs(P[0]) ** 1.7 + .10 * np.maximum(np.abs(P[1]) - .06, 0) ** 1.2
        rim = np.sqrt((P[0] / .158) ** 2 + ((P[1] + .008) / .188) ** 2) - 1
        brim = np.maximum(np.abs(z) - .0042, rim * .16)
        h = np.clip((P[2] - .03) / .125, 0, 1)
        crown = (np.sqrt((P[0] / (.097 - .018 * h)) ** 2 + ((P[1] + .008) / (.120 - .022 * h)) ** 2) - 1) * .085
        top = P[2] - .168 + .032 * np.exp(-(P[0] / .024) ** 2) - .10 * np.clip(P[1], -.1, .1) * .35
        crown = np.maximum(smax(crown, top, .022), .030 - P[2])
        crown = np.maximum(crown, -np.maximum(crown + .007, P[2] - .10))
        return np.minimum(sm(brim, crown, .010), 9)
    p, q = kit.carve(f, (-.20, -.23, -.02), (.20, .22, .20), .0034)
    return kit.finish('Cowboy hat', p, q, ('Headwear',), None, None, 2200)


PLAIN = kit.headwear
kit.headwear = cowboy_hat
kit.POSES['ride'] = {
    'thigh.L': (-52, -31, 0), 'shin.L': (56, 14, 0), 'foot.L': (-2, 8, 0), 'thigh.R': (-52, -31, 0), 'shin.R': (56, 14, 0), 'foot.R': (-2, 8, 0),
    'spine': (3, 0, 0), 'head': (3, 0, 10), 'upper_arm.L': (-20, 8, 0), 'forearm.L': (-38, 0, -30), 'upper_arm.R': (-6, 8, 0), 'forearm.R': (-42, 0, -8)}


def build(stage):
    mat = kit.mat
    horse, rider = stage.collection('Horse'), stage.collection('Rider')
    leather = mat('Saddle leather', (.115, .046, .018), .48, tint=False)
    parts = [
        solid('Horse coat', body, (-.42, -.98, .06), (.42, 1.52, 2.10), .0125, mat('Horse coat', WHITE, .52), 15000, coat_tint, 2),
        solid('Mane and tail', hair, (-.22, -1.16, .36), (.16, 1.24, 2.02), .0085, mat('Mane and tail', (.060, .026, .012), .6, tint=False), 5200),
        solid('Hooves', hooves, (-.24, -.82, -.02), (.24, .60, .12), .0075, mat('Hooves', (.050, .042, .036), .5, tint=False), 1200),
        solid('Saddle blanket', saddle_blanket, (-.40, -.45, 1.10), (.40, .40, 1.56), .0085, mat('Saddle blanket', (.30, .028, .030), .95, tint=False), 2200),
        solid('Saddle', saddle, (-.42, -.38, .74), (.42, .36, 1.74), .0080, leather, 5200),
        solid('Bridle', bridle, (-.16, .90, 1.42), (.16, 1.50, 2.02), .0045, mat('Bridle', (.050, .022, .012), .5, tint=False), 2600, smooth=0),
    ]
    eye = mat('Horse eye', (.010, .006, .004), .08, tint=False)
    for g in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=.0205, location=(g * .083, -1.147, 1.795))
        o = bpy.context.object
        o.name = 'Horse eye'
        o.data.materials.append(eye)
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
        parts.append(o)
    a = kit.person('Rider', 'm', 'm_adult', 'buzz', ['shirt', 'denim', 'jeans', 'boots'], dict(skin='fair', haircol='brown', iris='blue', Top='cream', Outer='denim', Bottom='washed', Shoe='brown', Headwear='sand', Belt='brown'),
                   'ride', (0, .035), 0, 0, 1.0, ['hat:cowboy'], None, rider, kit.BODY['m']['hip'] - SEAT - .055)
    bpy.context.view_layer.update()
    hand = a.matrix_world @ a.pose.bones['hand.L'].tail
    foot = [a.matrix_world @ a.pose.bones['foot.' + s].head for s in 'LR']
    for g in (1, -1):
        parts.append(tube('Rein', [(g * .070, -1.315, 1.555), (g * .15, -1.0, 1.50), (g * .13 + hand.x * .3, -.62, 1.55), tuple(hand), tuple(hand + V((0, .02, -.10)))], .0055, bpy.data.materials['Bridle']))
    for g, f in zip((1, -1), foot):  # stirrups below the rider's boots
        y, z = f.y - .055, f.z - .055
        parts.append(tube('Stirrup', [(g * abs(f.x) + dx, y, z + dz) for dx, dz in ((-.055, .0), (-.058, .07), (0, .145), (.058, .07), (.055, .0), (0, -.012), (-.055, 0))], .009, leather))
        parts.append(tube('Stirrup strap', [(g * abs(f.x), y, z + .14), (g * .33, -.09, 1.02), (g * .335, -.06, 1.18)], .014, leather))
    for o in parts:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        horse.objects.link(o)


if __name__ in ('__main__', 'egg'):
    with Stage('Horse and rider') as stage:
        build(stage)
        kit.person('Rider on foot', 'm', 'm_adult', 'buzz', ['shirt', 'denim', 'jeans', 'boots'], dict(skin='fair', haircol='brown', iris='blue', Top='cream', Outer='denim', Bottom='washed', Shoe='brown', Headwear='sand', Belt='brown'),
                   'hold', (1.5, -.9), 0, 0, 1.0, ['hat:cowboy'], None, stage.collection('Rider on foot'))
        floor = stage.collection('Presentation only · platform')
        me = bpy.data.meshes.new('Platform')
        me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(kit.mat('Studio floor', (.30, .31, .32), .8, tint=False))
        floor.objects.link(bpy.data.objects.new('Platform', me))
        stage.studio([('horse 1 front left', (4.3, -4.9, 1.9), (0, -.1, 1.15), 42), ('horse 2 side', (6.6, -.1, 1.6), (0, -.1, 1.2), 42), ('horse 3 behind', (-3.6, 4.6, 2.1), (0, 0, 1.15), 42), ('horse 4 heads', (1.7, -3.3, 2.0), (0, -.7, 1.85), 50)],
                     lights=[((5, -7, 7), 1500, 4, (0, 0, 1)), ((-7, -4, 4), 600, 4, (0, 0, 1)), ((0, 6, 7), 800, 5, (0, 0, 1))])
        print('triangles', triangles(stage.scene))
