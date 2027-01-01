"""Looks of the houses beside the U15 from Zuffenhausen to Stammheim.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
The houses around the terminus follow photographs, among them the town hall, whose roof the survey gets wrong; the paint and ornament of
the others are plausible guesses in the manner of their street.
"""
import math

import filder_houses
from filder_houses import SURVEY, home, office
from heslach_houses import ARCH, CAP, ROWS, SEG, SHUT, WIN, country, plain, town
from landmark_building import V, Wall, arch, disc, face, pick, turning
from street_houses import put, roofing, stone, street

STONES = ('ochre', 'cream', 'orange', 'light', 'sand', 'brick', 'yellow', 'light', 'cream', 'ochre')
PAINT = ('white', 'cream', 'light', 'yellow', 'cream', 'pink', 'white', 'light', 'orange', 'white')
PORSCHE = office('white', band='dark', trim='concrete', storey=3.6)
KNOWN = {
    'Freihofstraße 1': dict(use='old', town=True, wall='white', base='light', trim='yellow', win=WIN, storey=3.0, shop=False, dormer='Dormer', cover='brown'),      # inn
    'Freihofstraße 2': plain('lilac', shop=True, cover='tiles'), 'Freihofstraße 6': plain('grey', shop=True, cover='tiles'),
    'Freihofstraße 7': plain('yellow', shop=True, cover='tiles', dormer='Dormer', dormers=1, trim='light'), 'Freihofstraße 10': plain('orange', shop=True),
    'Asperger Straße 2': plain('white', shop=True), 'Asperger Straße 3': plain('cream', shop=True, cover='brown', dormer='Skylight'), 'Asperger Straße 8': plain('pink', cover='brown'),
    'Asperger Straße 6': dict(use='old', town=True, wall='cream', base='grey', trim='brown', win=SHUT, storey=2.9, plinth='grey', shop=False, dormer='Dormer', dormers=3),
    'Asperger Straße 1': plain('pink', shop=True), 'Kornwestheimer Straße 2': home('grey', town=True, trim='white', shop=True, storey=3.0),
    'Kornwestheimer Straße 4': home('white', town=True, trim='white', shop=True, storey=3.0), 'Möglinger Straße 1': country('white', base='white', trim='light', cover='brown', shop=False),
    'Kornwestheimer Straße 5': dict(use='old', town=True, wall='white', base='white', trim='light', win=SHUT, ground=WIN, storey=4.1, plinth='sand', shop=False, dormers=0, dormer='Skylight'),
    'Stammheimer Straße 104': home('white', trim='light', balcony=False, storey=3.2),                                                                # church of Christ's Nativity
    'Gäuweg 1': town('cream', base='sand', win=(WIN, SHUT), gable=(.5,), gablepart='Gable plain', side='cream'),
}
OTHERS = {                                                                     # OSM ways
    327150437: home('white', trim='white', storey=2.9), 145912680: dict(use='works', wall='white', trim='concrete'), 1456247079: PORSCHE, 537470599: PORSCHE, 537470601: PORSCHE,
    144461637: home('white', town=True, trim='white', shop=True, storey=3.0), 144940401: dict(use='works', wall='white', trim='white', shop=True),
}


def specs(h):
    faces = [r for p in h['parts'] for r in p['roofs']]
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    spec = OTHERS.get(h['id']) or KNOWN.get(h['address'])
    k, seed = pick(h['id'] % 7919), h['id'] % 613
    if spec or level or top < 7.5 or area > 420 or h['use'] not in ('apartments', 'yes', 'house'):
        spec = spec or dict(filder_houses.specs(h), town=True)
    elif h['address'].startswith('Stammheimer') and top > 12.5 and pick(seed, 1) < .8:                                   # tall houses of 1910 with gables to the street
        wall = STONES[int(k * 10)]
        spec = town(wall, trim='light' if wall in ('light', 'cream') else 'sand', win=(*ROWS[int(k * 50) % 5][:2], WIN), side='cream', gable=(.5,) if pick(seed, 7) < .55 else (),
                    gablepart='Gable plain', erker=(.5,) if pick(seed, 6) < .2 else ())
    elif pick(seed, 1) < .45:
        spec = country(STONES[int(k * 10)] if k * 30 % 1 < .35 else PAINT[int(k * 10)], base='sand' if k * 40 % 1 < .5 else 'light', storey=3.0)
    else:
        spec = plain(PAINT[int(k * 10)], **({'win': SHUT} if pick(seed, 2) < .4 else {}))
    return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec


def cut(poly, at, axis):
    "Where a level or upright line crosses a convex outline of (along, height) points."
    hits = [p[1 - axis] + (q[1 - axis] - p[1 - axis]) * (at - p[axis]) / (q[axis] - p[axis])
            for p, q in zip(poly, poly[1:] + poly[:1]) if (p[axis] - at) * (q[axis] - at) < 0]
    return (min(hits), max(hits)) if len(hits) > 1 else None


def framing(h, record, foot, floors):
    "Timber framing above the ground floor: sills, posts and braces, thin enough to stay behind the window frames."
    g, wood, ring = record['g'], stone('brown'), record['ring']
    for a, b in zip(ring, ring[1:] + ring[:1]):
        w = Wall(g, a, b)
        if w.L < 3:
            continue
        for part in h['parts']:
            for q in part['walls']:
                local = [((V(p[:2]) - V(a)).dot(w.d), p[2], abs((V(p[:2]) - V(a)).dot(w.n))) for p in q]
                if max(p[2] for p in local) > .15:
                    continue
                poly = [p[:2] for p in local]
                low, high = max(foot, min(p[1] for p in poly)), max(p[1] for p in poly)
                for z in floors:
                    c = cut(poly, z + .01, 1)
                    if c:
                        w.face(wood, *c, z - .1, z + .12, .016)
                n = max(2, round(w.L / 1.25))
                for i in range(n + 1):
                    u = min(max(w.L * i / n, .1), w.L - .1)
                    c = cut(poly, u, 0)
                    if c and c[1] > low + .3:
                        w.face(wood, u - .08, u + .08, max(low, c[0]), c[1] - .05, .014)
                for p, q in zip(poly, poly[1:] + poly[:1]):                    # rafters along the gable
                    if abs(p[1] - q[1]) > .4 * abs(p[0] - q[0]) > .4:
                        p, q = sorted((p, q))
                        face(g, wood, *(w.p(u, z, .018) for u, z in ((p[0], p[1] - .3), (q[0], q[1] - .3), (q[0], q[1] - .05), (p[0], p[1] - .05))))
        top = min(floors[1] if len(floors) > 1 else foot + 2.4, 99)
        for u, s in ((.1, 1), (w.L - .1, -1)):                                 # braces at the corners
            pts = [w.p(u + s * x, z, .02) for x, z in ((.95, foot), (1.15, foot), (.2, top - .1), (0, top - .1))]
            face(g, wood, *(pts if s > 0 else pts[::-1]))


def town_hall(record):
    "Arcade, half-timbered gable and clock turret, after photographs; their sizes are estimated."
    g, sand, dark, wood, white, red = record['g'], stone('sand'), stone('dark'), stone('brown'), stone('white'), roofing('tiles')
    w = Wall(g, (-15.55, 261.2), (-30.75, 262.6))                              # north side, towards the square
    for i in range(5):
        u = 1.75 + i * 2.95
        arch(w, sand, u, 1.42, .5, 2.55, .2)
        arch(w, dark, u, 1.08, .5, 2.5, .24)
    w.box(sand, 0, w.L, 8.45, 8.85, 0, .3)
    west = Wall(g, (-30.75, 262.6), (-31.75, 251.8))
    arch(west, sand, 1.75, 1.42, .5, 2.55, .2)
    arch(west, dark, 1.75, 1.08, .5, 2.5, .24)
    u, half, foot, eave, tip, o = 10.4, 2.5, 9.0, 12.0, 15.4, -.35             # cross gable
    depth = lambda z: (z - 8.9) / 7.5 * 5.43                                   # where the main roof has reached a height
    face(g, white, w.p(u - half, foot, o), w.p(u + half, foot, o), w.p(u + half, eave, o), w.p(u, tip, o), w.p(u - half, eave, o))
    for s in (-1, 1):
        side = [w.p(u + s * half, foot, o), w.p(u + s * half, eave, -depth(eave)), w.p(u + s * half, eave, o)]
        face(g, white, *(side if s > 0 else side[::-1]))
        lip = [w.p(u + s * (half + .35), eave - .47, .1), w.p(u + s * (half + .35), eave - .47, -depth(eave)), w.p(u, tip + .05, -depth(tip) - .1), w.p(u, tip + .05, .1)]
        face(g, red, *(lip if s > 0 else lip[::-1]))
        face(g, roofing('brown'), *(V(p) - V((0, 0, .14)) for p in (lip[::-1] if s > 0 else lip)))
        a, b = (u + s * (half + .35), eave - .47), (u, tip + .05)
        rim = [w.p(a[0], a[1] - .2, .1), w.p(b[0], b[1] - .2, .1), w.p(b[0], b[1], .1), w.p(a[0], a[1], .1)]
        face(g, wood, *(rim if s < 0 else rim[::-1]))
    top = lambda x: eave + (tip - eave) * (1 - abs(x) / half)
    for z in (foot + .35, 10.1, 11.9, 13.2):
        x = half if z <= eave else half * (tip - z) / (tip - eave)
        w.face(wood, u - x, u + x, z - .1, z + .1, o + .03)
    for i in range(-4, 5):
        x = i * half / 4 * .97
        w.face(wood, u + x - .07, u + x + .07, foot, top(x) - .05, o + .025)
    for x in (-1.2, 0, 1.2):
        put('Window', w, u + x, 10.25, 'brown', o + .05, .6, .75)
    c = V(w.p(u - 1.0, 0, -5.43))
    r, z0, z1 = .95, 15.2, 18.7                                                # clock turret on the ridge
    at = [(c.x + (w.d.x * s + w.n.x * t) * r, c.y + (w.d.y * s + w.n.y * t) * r) for s, t in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    mean = sum((V(p) for p in at), V((0, 0))) / 4
    for a, b in zip(at, at[1:] + at[:1]):
        t = Wall(g, a, b)
        if t.n.dot((V(a) + V(b)) / 2 - mean) < 0:
            t = Wall(g, b, a)
        t.face(dark, 0, t.L, z0, z1)
        disc(t, stone('red'), t.L / 2, 17.6, .72, .05, 16)
        disc(t, white, t.L / 2, 17.6, .52, .07, 16)
        t.box(wood, -.1, t.L + .1, 18.55, 18.75, -.1, .2)
    turning(g, red, c.x, c.y, [(1.65, 18.7), (1.45, 19.1), (1.2, 19.9), (.7, 20.6), (.14, 20.95), (.1, 21.6), (.2, 21.75), (.02, 22.6)], 8, False)


def details(h, record):
    if h['id'] == 145064552:
        town_hall(record)
    if h['id'] == 214785155:                                                   # Asperger Straße 6
        framing(h, record, 3.3, (3.35, 5.95, 8.6, 10.2))


def build(name, title, cameras):
    street(name, title, specs, details, cameras, SURVEY)
