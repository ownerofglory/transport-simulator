"""Looks of the houses beside the U12 from Löwentor along Nordbahnhofstraße to Budapester Platz.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
The brick houses of the railway and post workers on the east side and the Martinskirche follow photographs; the survey leaves out their
gables, turrets, the church tower and the arch of the Löwentor, whose sizes are estimated. The paint and ornament of the others are plausible guesses in the manner of their street.
"""
import json
import math

import filder_houses
import street_houses
from filder_houses import SURVEY, home, office
from heslach_houses import CAP, ROWS, SEG, SHUT, WIN, country, plain, town
from landmark_building import ROOT, V, Wall, arcade, beam, disc, face, grid, letters, pick, turning
from street_houses import placed, put, roofing, stone, street

STONES = ('ochre', 'cream', 'light', 'brick', 'sand', 'yellow', 'orange', 'light', 'pink', 'ochre')


def brick(wall, **more):
    return dict(use='old', town=True, wall=wall, base=wall, trim='sand', win=WIN, storey=4.2, plinth='plinth', shop=False, rim='brown', **{'dormer': 'Dormer', 'dormers': 2, 'cover': 'tiles', **more})


BRICKS = {                                                                     # OSM ways on the east side, from south to north
    508404936: brick('buff'), 492183282: brick('buff'), 492183283: brick('orange', dormers=0), 115504707: brick('orange'), 508461141: brick('buff'),          # Nos. 64 to 72
    171635020: brick('redbrick', dormers=1), 115506937: brick('redbrick', dormers=1), 171635023: brick('buff', dormer='Skylight', dormers=1),                 # 80, 82, 84
    171635024: brick('buff', dormer='Skylight', dormers=1), 115506939: brick('redbrick'), 115510281: brick('redbrick'), 171635038: brick('buff', dormers=0),  # 86, 92, 94, 96
    171635040: brick('buff', dormers=0), 171635012: brick('buff', dormers=1), 171635010: brick('buff', dormers=1), 115510288: brick('redbrick', dormers=1),   # 98 to 104
}
GABLES = {                                                                     # way: wall it stands on, (middle, half width, foot, height, kind)
    508404936: (((150.94, 487.85), (150.19, 470.99)), ((2.1, 2.0, 12.45, 4.4, 'cap'), (14.8, 2.0, 12.45, 4.4, 'cap'))),
    508461141: (((155.27, 581.78), (154.48, 565.09)), ((1.96, 1.95, 13.8, 4.2, 'point'), (14.75, 1.95, 13.8, 4.2, 'point'))),
    492183282: (((151.93, 510.15), (151.18, 493.34)), ((2.05, 2.0, 11.9, 4.6, 'point'), (14.8, 2.0, 11.9, 4.6, 'point'))),
    171635023: (((160.84, 700.89), (160.03, 684.08)), ((8.42, 2.9, 12.3, 5.0, 'steps'),)),
    171635020: (((160.02, 672.79), (159.55, 663.5)), ((4.6, 2.5, 17.0, 4.6, 'cap'),)),
    115506937: (((159.82, 680.55), (159.64, 675.84)), ((2.35, 1.9, 17.1, 3.6, 'cap'),)),
    171635038: (((47.13, -614.16), (47.11, -618.95)), ((2.4, 2.3, 13.8, 5.0, 'cap'),)),
    171635040: (((47.73, -597.68), (47.57, -609.54)), ((8.4, 2.3, 12.2, 4.8, 'cap'),)),
    171635012: (((47.05, -572.53), (47.4, -589.34)), ((8.42, 1.5, 11.4, 3.3, 'point'),)),
    115510288: (((46.76, -551.81), (47.22, -560.96)), ((4.6, 2.4, 16.7, 4.3, 'cap'),)),
}
EXTRA_GABLES = {171635040: (((47.38, -592.96), (47.32, -597.65)), ((2.35, 2.0, 11.6, 4.2, 'cap'),)), 115510288: (((46.76, -564.21), (46.96, -568.99)), ((2.4, 2.1, 15.5, 4.2, 'cap'),))}
TURRETS = {492183283: 'spire', 115504707: 'spire', 171635020: 'hood', 115506939: 'spire', 115510281: 'spire', 115510288: 'hood'}
OTHERS = {                                                                     # OSM ways
    81021432: dict(use='church', wall='rubble', trim='rubble', plinth='rubble', cover='tiles', blank=True),                                                  # Martinskirche
    1979921: office('concrete', band='concrete', trim='dark', storey=3.5, shop=False),                                                                        # employment agency
    492183281: plain('ochre', dormer='Dormer', dormers=1), 492183280: plain('orange', dormer='Dormer', dormers=2), 492193903: plain('orange', win=SHUT, dormer='Dormer', dormers=2),
    115504714: plain('cream', win=SHUT), 508461142: plain('cream', win=SHUT), 171635027: plain('cream'), 171635030: plain('cream'),
    51165791: dict(use='old', wall='cream', trim='sand', win=WIN, storey=4.6, pitch=4, plinth='sand', dormers=0, dormer='Skylight', nodoor=True, cover='tiles'),  # gate lodges of the royal park
    497248646: dict(use='works', wall='concrete', trim='concrete'), 103072109: plain('cream', storey=3.6, dormers=0, dormer='Skylight'),
    94064421: office('white', band='concrete', trim='concrete'), 1059887307: office('white', band='dark', trim='concrete'), 7422915: office('concrete', band='white', trim='concrete'),
    30136820: office('concrete', band='concrete', trim='dark'), 464448667: office('white', band='dark', trim='white'), 115510259: office('white', band=None, trim='concrete'),
    463500656: home('light', town=True, trim='white', storey=3.1, balcony=False), 134647014: office('light', band='concrete', trim='concrete'),
}
LOEWENTOR = [(-9.91, 342.51), (-13.67, 338.37), (-14.72, 339.31), (-16.72, 337.09), (-17.46, 337.7), (-21.54, 333.26), (-20.84, 332.55), (-22.63, 330.6), (-21.59, 329.52), (-25.32, 325.42), (-20.73, 321.25), (-16.12, 326.32), (-20.53, 330.32), (-14.54, 336.92), (-9.92, 332.72), (-5.04, 338.1)]
outlines = {}


def specs(h):
    if 'Window twin' not in street_houses.PARTS:
        twin()
    faces = [r for p in h['parts'] for r in p['roofs']]
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    k, seed = pick(h['id'] % 7919), h['id'] % 613
    number = int(''.join(c for c in h['address'].split()[-1].split('-')[0] if c.isdigit()) or 0) if h['address'].startswith('Nordbahnhofstraße') else 0
    spec = BRICKS.get(h['id']) or OTHERS.get(h['id'])
    if spec:
        pass
    elif number in (63, 65, 67):
        spec = plain('cream', win=SHUT, storey=3.0, dormer='Dormer', dormers=2)
    elif 69 <= number <= 109 and not level and area < 420:                     # old tenements and a few plain houses between them
        wall = STONES[int(k * 10)]
        spec = plain(('white', 'cream', 'light')[int(k * 3)], **({'win': SHUT} if pick(seed, 2) < .5 else {})) if pick(seed, 1) < .3 else country(wall) if top < 14 else town(
            wall, trim='light' if wall in ('light', 'cream') else 'sand', side='cream', win=(*ROWS[int(k * 50) % 5][:2], WIN), erker=(.5,) if pick(seed, 6) < .2 else ())
    else:
        spec = dict(filder_houses.specs(h), town=True)
    return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec


def twin():
    "two sashes side by side with a stone post between them"
    p, w, high = street_houses.Part('Window twin'), .92, 1.95
    street_houses.PARTS['Window twin'] = p
    street_houses.FAR['Window twin'] = 'Far Plain'
    street_houses.opening(p, 2 * w + .2, high)
    p.box(street_houses.T, -.1, .1, 0, .10, 0, high)
    for m in (-w / 2 - .1, w / 2 + .1):
        p.front(street_houses.GL, m - w / 2, m + w / 2, 0, high, .02)
        for x in (m - w / 2 + .035, m + w / 2 - .035):
            p.front(street_houses.SASH, x - .035, x + .035, 0, high, .045)
        for z in (.04, high * .7, high - .04):
            p.front(street_houses.SASH, m - w / 2, m + w / 2, z - .04, z + .04, .05)


def free(w, own, z=1):
    "whether a wall stands in the open"
    q = V(w.p(w.L / 2, 0, .6)[:2])
    return not any(street_houses.within((q.x, q.y), ring) for ring in outlines.values())


def masonry(h, record, wall):
    "red blocks at the corners and red arches over the windows"
    g, red = record['g'], stone('red' if wall == 'redbrick' else 'brick')
    bays = []
    for part in h['parts']:
        for q in part['walls']:
            feet = [p for p in q if p[2] < .1]
            if len(feet) != 2 or math.dist(feet[0][:2], feet[1][:2]) < 1.5:
                continue
            w = Wall(g, feet[0][:2], feet[1][:2])
            if not free(w, h['id']):
                continue
            bays.append(w)
            eave = min(p[2] for p in q if p[2] > .1)
            for i in range(int((eave - .9) / .68)):
                z, wide = .55 + i * .68, .62 if i % 2 else .38
                w.face(red, 0, wide, z, z + .36, .03)
                w.face(red, w.L - wide, w.L, z, z + .36, .03)
    done = set()
    for i, (group, part, at, yaw, sx, sz, trim) in reversed(list(enumerate(placed))):
        if group != g or part != 'Window':
            continue
        d = V((-math.cos(yaw), -math.sin(yaw)))
        n, foot, half = V((d.y, -d.x)), V(at[:2]), .72 * sx
        bay = next((w for w in bays if 3.4 < w.L < 5.3 and w.d.dot(d) > .99 and abs((foot - w.a).dot(w.n)) < .04 and -.1 < (foot - w.a).dot(w.d) < w.L + .1), None)
        if bay:                                                                # turret and gable bays have one double window per floor
            key = (bay.a.x, bay.a.y, round(at[2], 1))
            if key in done:
                placed.pop(i)
                continue
            done.add(key)
            foot = V(bay.p(bay.L / 2, 0)[:2])
            placed[i] = (group, 'Window twin', (foot.x, foot.y, at[2]), yaw, 1, sz, trim)
            half = 1.2
        z = at[2] + 2.11 * sz
        p = lambda u, up: (foot.x + d.x * u + n.x * .035, foot.y + d.y * u + n.y * .035, z + up)
        face(g, red, p(-half, 0), p(half, 0), p(half + .16, .2), p(half * .55, .42), p(0, .5), p(-half * .55, .42), p(-half - .16, .2))


def gable(h, record, a, b, u, half, z, high, kind, wall):
    "brick gable flush with the front, with a stone coping; its roof runs back into the main roof"
    g, sand, red, tiles, o = record['g'], stone('sand'), stone('red' if wall == 'redbrick' else 'brick'), roofing('tiles'), .07
    w = Wall(g, a, b)
    bricks, deep = stone(wall), high / .9
    if kind == 'steps':
        n, step = 5, half / 5
        for i in range(n):
            up = z + high * (i + 1) / n
            for s in (-1, 1):
                u0, u1 = sorted((u + s * (half - i * step), u + s * (half - (i + 1) * step)))
                w.box(bricks, u0, u1, z - .3, up, -.4, o)
                face(g, bricks, w.p(u1, z - .3, -.4), w.p(u0, z - .3, -.4), w.p(u0, up, -.4), w.p(u1, up, -.4))
                w.box(sand, u0 - .05, u1 + .05, up, up + .14, -.45, o + .06)
        high -= .6
    else:
        face(g, bricks, w.p(u - half, z - .4, o), w.p(u + half, z - .4, o), w.p(u + half, z, o), w.p(u, z + high, o), w.p(u - half, z, o))
        for s in (-1, 1):
            edge = [w.p(u + s * (half + .12), z, o + .1), w.p(u, z + high + .2, o + .1), w.p(u, z + high - .2, o + .1), w.p(u + s * (half - .12), z, o + .1)]
            face(g, sand, *(edge if s < 0 else edge[::-1]))
            lid = [w.p(u + s * (half + .12), z, o + .1), w.p(u, z + high + .2, o + .1), w.p(u, z + high + .2, -.35), w.p(u + s * (half + .12), z, -.35)]
            face(g, sand, *(lid if s > 0 else lid[::-1]))
            at = u + s * (half - .05)
            w.box(sand, at - .22, at + .22, z - .35, z + .25, -.3, o + .16)
    for s in (-1, 1):                                                          # roof behind, closed on the inner side by the main roof
        slope = [w.p(u + s * half, z, -.3), w.p(u, z + high, -.3), w.p(u, z + high, -deep), w.p(u + s * half, z, -.3)]
        face(g, tiles, *(slope[:3] if s > 0 else slope[2::-1]))
    face(g, bricks, w.p(u + half, z, -.32), w.p(u - half, z, -.32), w.p(u, z + high, -.32))
    if kind != 'point':
        top = z + high + (.6 if kind == 'steps' else .1)
        w.box(stone(wall), u - .38, u + .38, top - .2, top + .75, -.35, o + .05)
        c = w.p(u, 0, -.14)
        w.box(sand, u - .48, u + .48, top + .75, top + .9, -.45, o + .15)
        turning(g, sand, c[0], c[1], [(.36, top + .9), (.33, top + 1.1), (.2, top + 1.27), (.01, top + 1.34)], 8)
    else:
        w.box(sand, u - .16, u + .16, z + high + .05, z + high + .5, -.2, o + .12)
    sill, tall = z + .35, min(1, high / 4.6)
    if half > 2.2:
        put('Window twin', w, u, sill, 'sand', o, .8, tall * .85)
    else:
        put('Window', w, u, sill, 'sand', o, .85, tall * .85)
    if kind != 'steps' and high > 4:
        disc(w, red, u, z + high * .68, .34, o + .03, 10)
        disc(w, sand, u, z + high * .68, .2, o + .05, 10)


def turret(h, record, wall, kind):
    "steep roof over the cut corner; the survey flattens it into the main roof"
    g, bricks, sand, red = record['g'], stone(wall), stone('sand'), stone('red' if wall == 'redbrick' else 'brick')
    edges = [(Wall(g, a[:2], b[:2]), min(p[2] for p in q if p[2] > .1)) for part in h['parts'] for q in part['walls']
             for a, b in zip(*[[p for p in q if p[2] < .1][i:i + 1] for i in (0, 1)]) if math.dist(a[:2], b[:2]) > .1]
    cut, eave = next((w, z) for w, z in edges if 1.5 < w.L < 2.3 and abs(w.d.x) > .35 and abs(w.d.y) > .35)
    end = lambda w: V(w.p(w.L, 0)[:2])
    before = min((w for w, _ in edges if 3.4 < w.L < 5.4), key=lambda w: (end(w) - cut.a).length)
    after = min((w for w, _ in edges if 3.4 < w.L < 5.4), key=lambda w: (w.a - end(cut)).length)
    p0, p3 = before.a, end(after)
    t = (after.a - before.a).cross(after.d) / before.d.cross(after.d)
    corner = before.a + before.d * t
    ring = [p0, cut.a.copy(), end(cut), p3, p0 + p3 - corner]
    mid = (p0 + p3) / 2
    low = eave
    if kind == 'hood':                                                         # a low storey of small windows under the roof
        eave += 2.3
        for a, b in zip(ring, ring[1:] + ring[:1]):
            w = Wall(g, a, b)
            w.face(bricks, 0, w.L, low - .3, eave, .03)
            w.box(sand, 0, w.L, low + .1, low + .3, 0, .14)
            for u in ((w.L / 2,) if w.L < 3 else (w.L / 2 - .95, w.L / 2, w.L / 2 + .95)):
                put('Window', w, u, low + .6, 'sand', .03, .62, .58)
    top, flat_top = (25.6, .24) if kind == 'hood' else (24.5, 0)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        w = Wall(g, a, b)
        w.box(sand, -.1, w.L + .1, eave - .28, eave, -.1, .3)
        o = [(*(mid + (V(p) - mid) * 1.13), eave - .02) for p in (a, b)]
        u = [(*(mid + (V(p) - mid) * flat_top), top) for p in (b, a)]
        face(g, roofing('tiles'), *o, *(u if flat_top else u[:1]))
        if flat_top:
            face(g, roofing('brown'), *u[::-1], (*mid, top))
            v = Wall(g, *(V(p[:2]) for p in u[::-1]))
            v.box(stone('brown'), -.06, v.L + .06, top - .1, top + .16, -.1, .08)
    if not flat_top:
        turning(g, sand, mid.x, mid.y, [(.17, top - .35), (.15, top), (.24, top + .2), (.1, top + .45), (.05, top + .9), (.01, top + 1.7)], 8)
        w, m = cut, cut.L / 2                                                  # little brick gable in front of the spire
        o0, o1 = -1.5, .12
        w.box(bricks, m - .72, m + .72, eave - .05, eave + 1.5, o0, o1)
        w.box(sand, m - .86, m + .86, eave + 1.5, eave + 1.66, o0, o1 + .12)
        tip = [w.p(m - .8, eave + 1.66, o1), w.p(m + .8, eave + 1.66, o1), w.p(m, eave + 2.6, o1)]
        face(g, bricks, *tip)
        for s in (-1, 1):
            lid = [w.p(m + s * .9, eave + 1.62, o1 + .1), w.p(m, eave + 2.72, o1 + .1), w.p(m, eave + 2.72, o0 - .6), w.p(m + s * .9, eave + 1.62, o0)]
            face(g, sand, *(lid if s > 0 else lid[::-1]))
        disc(w, red, m, eave + .85, .36, .15, 10)
        disc(w, stone('dark'), m, eave + .85, .24, .17, 10)


def loewentor(h, g):
    "sandstone arch with the lion between the two lodges"
    sand, dark, gold, foot = stone('sand'), stone('dark'), stone('yellow'), stone('sand')
    for part in h['parts']:
        for q in part['walls']:
            a, b = [p[:2] for p in q if p[2] < .1]
            w = Wall(g, a, b)
            face(g, foot, w.p(0, -20), w.p(w.L, -20), w.p(w.L, .46), w.p(0, .46))
            for u in (0, w.L - .55):
                w.box(sand, u, u + .55, .4, 4.3, 0, .06)
            w.box(sand, -.06, w.L + .06, 4.1, 4.6, 0, .14)
    a, b = V((-11.96, 335.77)), V((-18.84, 328.05))
    front, L = Wall(g, a, b), (b - a).length
    c, half = L / 2, 3.45
    for w in (front, Wall(g, b, a)):
        arcade(w, sand, [c], 1.85, -.5, 5.1, 8.3, .8, c - half, c + half, thick=1.6 if w is front else 0)
        for u0, u1 in ((0, c - half), (c + half, L)):
            arcade(w, sand, [(u0 + u1) / 2], .58, -.5, 2.7, 4.1, .4, u0, u1, thick=.8 if w is front else 0)
            w.box(sand, u0, u1, 4.1, 4.5, -.1, .6)
        for k in (-1, 1):
            u = c + k * 2.75
            w.box(sand, u - .5, u + .5, -.5, 1.05, .7, 1.75)
            x, y, _ = w.p(u, 0, 1.22)
            turning(g, sand, x, y, [(.46, 1.05), (.46, 1.2), (.37, 1.32), (.36, 3), (.31, 6.15), (.36, 6.3)], 12)
            w.box(sand, u - .46, u + .46, 6.3, 6.6, .7, 1.68)
            w.box(sand, u - .5, u + .5, 6.6, 8.3, .7, 1.6)
            w.box(sand, u - .68, u + .68, 8.3, 8.75, .7, 1.85)
            turning(g, dark, x, y, [(.34, 8.95), (.36, 9.15), (.22, 9.4), (.3, 9.65), (.2, 9.95), (.01, 10.1)], 8)
            w.box(sand, u - .5, u + .5, 8.75, 8.98, .6, 1.7)
        w.box(sand, c - half - .2, c + half + .2, 8.3, 8.75, 0, 1.05)
        w.box(sand, c - 2.3, c + 2.3, 8.75, 9.35, -.1, .75)
        w.box(sand, c - 1.5, c + 1.5, 9.35, 9.8, -.1, .6)
        for i in range(12):                                                    # voussoirs are left out, the arch has one raised ring
            t0, t1 = math.pi * i / 12, math.pi * (i + 1) / 12
            at = lambda r, t: w.p(c + r * math.cos(t), 5.1 + r * math.sin(t), .88)
            face(g, sand, at(1.85, t0), at(2.25, t0), at(2.25, t1), at(1.85, t1))
    for k in (-1, 1):                                                          # ends of the arch above the side passages
        e = Wall(g, *[front.p(c + k * half, 0, o)[:2] for o in ((.8, -.8) if k < 0 else (-.8, .8))])
        e = e if e.n.dot(front.d) * k > 0 else Wall(g, *[front.p(c + k * half, 0, o)[:2] for o in ((-.8, .8) if k < 0 else (.8, -.8))])
        e.face(sand, 0, 1.6, 4.1, 8.3)
    letters(g, gold, 'ROSENSTEIN', .6, lambda x, y: front.p(c + x, 7.84 + y, .84), 1.1)
    for i in range(13):                                                        # iron gate
        u = c - 1.8 + i * .3
        beam(g, dark, front.p(u, 0), front.p(u, 2.7), .045)
    for z in (.3, 1.3, 2.5):
        beam(g, dark, front.p(c - 1.85, z), front.p(c + 1.85, z), .07)
    def blob(u, z, along, across, high):
        x, y, _ = front.p(c + u, 0)
        rows = [[(x + front.d.x * along * math.cos(t) * math.cos(q) - front.n.x * across * math.cos(t) * math.sin(q),
                  y + front.d.y * along * math.cos(t) * math.cos(q) - front.n.y * across * math.cos(t) * math.sin(q), z + high * math.sin(t))
                 for q in (2 * math.pi * k / 10 for k in range(11))] for t in (-1.5, -.9, -.4, 0, .4, .9, 1.5)]
        grid(g, dark, rows)
    for row in ((.05, 10.95, .85, .27, .3), (.62, 10.95, .36, .3, .4), (-.52, 11.1, .42, .36, .55), (-.72, 11.6, .36, .33, .4), (-1.02, 11.52, .22, .17, .17)):   # lion: body, hips, chest, mane, muzzle
        blob(*row)
    for u, o in ((-.55, .18), (.55, .18), (.78, -.18)):
        beam(g, dark, front.p(c + u, 9.8, o), front.p(c + u, 10.9, o), .19)
    beam(g, dark, front.p(c - 1.15, 10.95, -.1), front.p(c - .55, 11.0, -.1), .17)                                  # paw on the shield
    for (u0, z0), (u1, z1) in (((.9, 11.05), (1.2, 10.75)), ((1.2, 10.75), (1.25, 10.1))):
        beam(g, dark, front.p(c + u0, z0), front.p(c + u1, z1), .08)
    for w, k in ((front, -1), (Wall(g, b, a), 1)):
        disc(w, dark, c - 1.2 if k < 0 else c + 1.2, 10.45, .6, .12, 14)


def martinskirche(g):
    "bell tower of 1937 beside the east gable"
    wall, trim, dark, tiles = stone('rubble'), stone('light'), stone('dark'), roofing('tiles')
    at = [(174.95, 415.6), (180.35, 415.3), (180.62, 421.3), (175.2, 421.6)]
    c = (sum(p[0] for p in at) / 4, sum(p[1] for p in at) / 4)
    glass = stone('dark')
    south, north = Wall(g, (145.05, 402.11), (174.94, 400.79)), Wall(g, (175.58, 415.84), (147.71, 417.26))
    for i in range(6):
        u = 3.2 + i * 4.7
        for z, high, wide in ((6.2, 3.4, .85), (1.4, 1.1, .6)):
            south.box(trim, u - wide - .14, u + wide + .14, z - .16, z + high + .16, 0, .05)
            south.face(glass, u - wide, u + wide, z, z + high, .07)
            south.face(trim, u - .05, u + .05, z, z + high, .09)
    north.box(trim, .8, 26.8, 6.3, 6.5, 0, .1)
    for i in range(20):
        north.face(glass, .9 + i * 1.3, 2.05 + i * 1.3, 6.5, 9.2, .05)
    for w, us in ((Wall(g, (145.74, 417.28), (145.05, 402.11)), (4.4, 10.8)), (Wall(g, (179.48, 400.28), (179.98, 415.3)), (3.4, 7.3, 11.2))):
        for u in us:
            for x in (-.62, .62):
                w.face(glass, u + x - .5, u + x + .5, 6.4, 8.8, .05)
                w.face(glass, u + x - .5, u + x + .5, 1.6, 3.1, .05)
    for a, b in zip(at, at[1:] + at[:1]):
        w = Wall(g, a, b)
        w.face(wall, 0, w.L, -20, 19)
        for s in (-.72, .72):
            w.face(dark, w.L / 2 + s - .55, w.L / 2 + s + .55, 15.6, 18.5, .03)
        w.box(trim, w.L / 2 - .17, w.L / 2 + .17, 15.6, 18.5, 0, .1)
        w.box(trim, w.L / 2 - 1.4, w.L / 2 + 1.4, 15.35, 15.6, 0, .14)
        w.face(stone('brick'), w.L - 1.25, w.L - .1, 17.3, 18.45, .05)         # clock
        disc(w, stone('yellow'), w.L - .68, 17.88, .42, .07, 12)
        disc(w, stone('brick'), w.L - .68, 17.88, .34, .09, 12)
        for z in (5.2, 9.6):
            w.face(dark, w.L / 2 - .32, w.L / 2 + .32, z, z + 1.2, .03)
        q = [(c[0] + (p[0] - c[0]) * 1.13, c[1] + (p[1] - c[1]) * 1.13, 18.8) for p in (a, b)]
        face(g, tiles, *q, (*c, 24.6))
        face(g, roofing('brown'), *q[::-1], (*c, 19.0))
    turning(g, trim, *c, [(.1, 24.4), (.05, 25.2), (.16, 25.4), (.01, 26)], 6)


def details(h, record):
    i = h['id']
    if i in BRICKS:
        wall = BRICKS[i]['wall']
        for (a, b), rows in (x[i] for x in (GABLES, EXTRA_GABLES) if i in x):
            for row in rows:
                gable(h, record, a, b, *row, wall)
        masonry(h, record, wall)
    if i in TURRETS:
        turret(h, record, BRICKS[i]['wall'], TURRETS[i])
    if i == 81021432:
        martinskirche(record['g'])
    if i == 51165791:
        loewentor(h, record['g'])
        record['ring'] = [V(p) for p in LOEWENTOR]                             # both lodges, so that no plain building stays around the gate
        record['front'] = list(range(len(LOEWENTOR)))


def build(name, title, cameras):
    outlines.update({h['id']: [V(p) for p in h['ring']] for h in json.loads((ROOT / 'tools/street-houses.json').read_text())[name]['houses']})
    street(name, title, specs, details, cameras, SURVEY)
