"""Looks of the houses beside the U7 and U15 on Ludwigsburger Straße in Zuffenhausen.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
Ludwigsburger Straße 9 and 68, the district town hall and the Pauluskirche follow photographs; the survey leaves out their curved gables
and towers, whose sizes are estimated. The paint and ornament of the others are plausible guesses in the manner of their street.
"""
import math

import filder_houses
from filder_houses import SURVEY, home, office
from heslach_houses import ROWS, SHUT, WIN, country, plain, town
from landmark_building import V, Wall, arch, disc, face, pick, turning
from street_houses import put, roofing, stone, street

STONES = ('ochre', 'cream', 'light', 'orange', 'sand', 'yellow', 'brick', 'light', 'pink', 'cream')
PAINT = ('white', 'cream', 'light', 'yellow', 'cream', 'white', 'pink', 'light', 'orange', 'white')
KNOWN = {
    'Ludwigsburger Straße 9': dict(use='old', wall='red', base='red', trim='cream', win=SHUT, ground=WIN, storey=3.7, plinth='concrete', dormers=0, dormer='Skylight', shop=False, cover='brown'),
    'Ludwigsburger Straße 68': dict(use='old', town=True, wall='salmon', base='salmon', trim='sand', win=WIN, storey=3.9, plinth='sand', nodoor=True, dormers=0, dormer='Skylight', shop=False, cover='slate'),
    'Emil-Schuler-Platz 1': home('pink', trim='white', balcony=False, storey=4.3, pitch=3.9, dormer='Dormer', dormers=8, shop=False),                         # town hall
    'Unterländer Straße 15': dict(use='church', wall='rubble', trim='sand', plinth='rubble', cover='tiles'),                                                  # Pauluskirche
    'Ludwigsburger Straße 109': home('white', town=True, trim='white', storey=3.1, balcony=False, shop=True),
    'Ludwigsburger Straße 100': office('white', band='concrete', trim='white', storey=3.9), 'Zuffenhäuser Kelterplatz 1': office('white', band='concrete', trim='concrete'),
    'Hohensteinstraße 25': office('light', band=None, trim='concrete', storey=3.8), 'Ludwigsburger Straße 11': office('white', band='dark', trim='concrete'),
    'Emil-Schuler-Platz 3': office('white', band='concrete', trim='concrete'), 'Ludwigsburger Straße 61': dict(use='works', wall='white', trim='concrete', shop=True),
}
for n in (52, 54, 56, 58, 60):
    KNOWN[f'Ludwigsburger Straße {n}'] = plain('cream', storey=2.9, dormer='Dormer', dormers=2)
OTHERS = {199160922: office('concrete', band='white', trim='concrete'), 230150804: dict(use='works', wall='white', trim='concrete', shop=True),                # OSM ways
          149968059: dict(use='works', wall='concrete', trim='concrete'), 812714525: dict(use='works', wall='cream', trim='concrete', shop=True)}


def specs(h):
    faces = [r for p in h['parts'] for r in p['roofs']]
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    spec = OTHERS.get(h['id']) or KNOWN.get(h['address'])
    k, seed = pick(h['id'] % 7919), h['id'] % 613
    if spec:
        pass
    elif level or top < 9 or area > 420:
        spec = dict(filder_houses.specs(h), town=True)
    elif pick(seed, 1) < .3 and top > 13.5:
        wall = STONES[int(k * 10)]
        spec = town(wall, trim='light' if wall in ('light', 'cream') else 'sand', win=(*ROWS[int(k * 50) % 5][:2], WIN), side='cream', gable=(.5,) if pick(seed, 7) < .2 else (), gablepart='Gable plain')
    elif pick(seed, 1) < .6:
        spec = country(STONES[int(k * 10)] if k * 30 % 1 < .5 else PAINT[int(k * 10)], base='sand' if k * 40 % 1 < .5 else 'light', storey=3.1)
    else:
        spec = plain(PAINT[int(k * 10)], **({'win': SHUT} if pick(seed, 2) < .45 else {}))
    return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec


def curved_gable(g, w, u, foot, half, wall, trim, cover, o=.1, slope=.95):
    "half: outline from the foot to the top as (distance from the middle, height); closed backwards against the main roof"
    ring = [(x, z) for x, z in half] + [(-x, z) for x, z in half[-2 if half[-1][0] == 0 else -1::-1]]
    face(g, stone(wall), *[w.p(u + x, foot + z, o) for x, z in [(half[0][0], -.3)] + ring + [(-half[0][0], -.3)]])
    for (a, za), (b, zb) in zip(ring, ring[1:]):
        k = .9
        face(g, stone(trim), w.p(u + a, foot + za, o + .09), w.p(u + b, foot + zb, o + .09), w.p(u + b * k, foot + zb * k, o + .09), w.p(u + a * k, foot + za * k, o + .09))
        face(g, stone(trim), w.p(u + b, foot + zb, o + .09), w.p(u + a, foot + za, o + .09), w.p(u + a, foot + za, -.3), w.p(u + b, foot + zb, -.3))
        face(g, roofing(cover), w.p(u + b, foot + zb - .12, -.25), w.p(u + a, foot + za - .12, -.25), w.p(u + a, foot + za - .12, -za / slope - .4), w.p(u + b, foot + zb - .12, -zb / slope - .4))
    back = [w.p(u + x, foot + z, -.3) for x, z in ring]
    face(g, stone(wall), *back[::-1])


def villa_siegel(g):
    w = Wall(g, (-120.43, -355.31), (-120.04, -347.95))
    cream, u = stone('cream'), w.L / 2
    w.box(stone('red'), .1, w.L - .1, 4.1, 7.9, -.2, .5)                       # upper floor, flush with the gable
    w.box(cream, 0, w.L, 3.95, 4.15, 0, .6)
    for s in (-1.55, 1.55):
        put('Window shutters', w, u + s, 5.3, 'cream', .5, .95, 1.1)
    curved_gable(g, w, u, 7.9, [(3.3, 0), (3.2, .9), (2.8, 1.9), (2.1, 2.75), (1.15, 3.35), (0, 3.55)], 'red', 'cream', 'brown', .5)
    for m, r, o in ((cream, (.85, .58), .62), (stone('dark'), (.66, .4), .64)):                                         # oval window
        face(g, m, *[w.p(u + r[0] * math.cos(t), 9.55 + r[1] * math.sin(t), o) for t in (2 * math.pi * k / 14 for k in range(14))])
    w.box(cream, 0, w.L, 7.75, 7.95, 0, .6)


def house_68(g):
    w, sand = Wall(g, (2.22, -138.48), (-1.8, -151.9)), stone('sand')
    u = w.L / 2
    for s in (.35, w.L - .35):
        w.box(sand, s - .35, s + .35, .45, 8.1, 0, .09)
    for s in (-2.45, 2.45):                                                    # sandstone bay with pilasters
        w.box(sand, u + s - .28, u + s + .28, -1, 8.5, -.2, 1.6)
    w.box(sand, u - 2.3, u + 2.3, -1, 8.5, -.2, 1.4)
    for z in (1.5, 5.2):
        put('Window', w, u, z, 'sand', 1.4, 1.5, .95)
        for s in (-1.62, 1.62):
            put('Window', w, u + s, z, 'sand', 1.4, .7, .95)
    w.box(sand, u - 2.95, u + 2.95, 8.5, 8.85, -.5, 1.75)
    curved_gable(g, w, u, 8.85, [(2.5, 0), (2.5, 1.45), (2.15, 1.65), (2.0, 2.3), (1.65, 2.85), (1.15, 3.2), (.95, 3.25), (.9, 3.5), (0, 3.65)], 'salmon', 'sand', 'slate', 1.1)
    for s in (-.75, .75):
        put('Window', w, u + s, 8.95, 'sand', 1.1, .72, .6)
    disc(w, sand, u, 11.3, .52, 1.22, 14)
    disc(w, stone('dark'), u, 11.3, .36, 1.24, 14)


def town_hall(g):
    "stair block and clock tower on the side of the square"
    w, pink, white, copper = Wall(g, (31.54, 214.99), (29.44, 163.28)), stone('pink'), stone('white'), roofing('copper')
    u = 25.8
    w.box(pink, u - 2.7, u + 2.7, -1, 15.6, -3.2, .9)
    for z in (4.9, 9.2):
        for s in (-1.2, 1.2):
            put('Window plain', w, u + s, z, 'white', .9, .75, 1)
    w.box(stone('dark'), u - 1.1, u + 1.1, .2, 3.1, .5, .95)
    w.box(stone('light'), u - 1.9, u + 1.9, 3.1, 3.35, .5, 1.9)
    at = [w.p(u + x, 0, o)[:2] for x, o in ((3.0, 1.2), (3.0, -3.4), (-3.0, -3.4), (-3.0, 1.2))]
    c = (sum(p[0] for p in at) / 4, sum(p[1] for p in at) / 4)
    for a, b in zip(at, at[1:] + at[:1]):
        face(g, roofing('brown'), (*b, 15.6), (*a, 15.6), (*c, 17.6))
    k = [(1.75, 1.1), (1.1, 1.75), (-1.1, 1.75), (-1.75, 1.1), (-1.75, -1.1), (-1.1, -1.75), (1.1, -1.75), (1.75, -1.1)]
    ring = [(c[0] + w.d.x * a + w.n.x * b, c[1] + w.d.y * a + w.n.y * b) for a, b in k]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        t = Wall(g, b, a)
        t.face(pink, 0, t.L, 15, 27.2)
        face(g, copper, (*[c[i] + (b[i] - c[i]) * 1.16 for i in (0, 1)], 27.2), (*[c[i] + (a[i] - c[i]) * 1.16 for i in (0, 1)], 27.2), (*c, 28.4))
        face(g, white, *[(*[c[i] + (p[i] - c[i]) * 1.16 for i in (0, 1)], 27.15) for p in (a, b)], (*c, 27.15))
        if t.L > 2:
            disc(t, white, t.L / 2, 25.2, .95, .05, 18)
            disc(t, pink, t.L / 2, 25.2, .82, .07, 18)
            for m in range(12):
                q = math.pi * m / 6
                disc(t, stone('dark'), t.L / 2 + .68 * math.sin(q), 25.2 + .68 * math.cos(q), .07, .09, 4)
            t.face(stone('dark'), t.L / 2 - .04, t.L / 2 + .04, 25.2, 25.8, .1)
            t.face(stone('dark'), t.L / 2, t.L / 2 + .42, 25.16, 25.24, .1)
            t.face(stone('dark'), t.L / 2 - .2, t.L / 2 + .2, 19.5, 20.6, .04)
    turning(g, stone('yellow'), *c, [(.05, 28.3), (.05, 29.1), (.2, 29.3), (.05, 29.5), (.01, 30.6)], 6)


def pauluskirche(g):
    "tower over the north arm"
    wall, sand, dark, pale = stone('rubble'), stone('sand'), stone('dark'), stone('light')
    d, n, c, r = V((-.981, .193)), V((.193, .981)), V((-94.9, 241.6)), 3.4
    at = [c + d * a * r + n * b * r for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    for a, b in zip(at, at[1:] + at[:1]):
        w = Wall(g, a, b)
        m = w.L / 2
        w.face(wall, 0, w.L, .2, 31)
        arch(w, sand, m, 1.75, 19.6, 23.0, .05)
        for s in (-1.05, 0, 1.05):
            arch(w, dark, m + s, .42, 19.9, 22.9, .09, 8)
        w.box(sand, -.15, w.L + .15, 19.1, 19.4, -.1, .2)
        for s in range(7):
            w.box(sand, .25 + s * 1.0, .55 + s * 1.0, 25.0, 25.5, -.1, .55)
        w.box(sand, -.5, w.L + .5, 25.5, 25.8, -.1, .75)                       # gallery
        w.box(sand, -.5, w.L + .5, 26.6, 26.8, .55, .75)
        for s in range(13):
            w.box(sand, -.4 + s * .62, -.26 + s * .62, 25.8, 26.6, .58, .7)
        disc(w, sand, m, 28.9, 1.35, .06, 20)
        disc(w, dark, m, 28.9, 1.15, .09, 20)
        for k in range(12):
            q = math.pi * k / 6
            disc(w, stone('yellow'), m + .95 * math.sin(q), 28.9 + .95 * math.cos(q), .1, .12, 4)
        w.face(stone('yellow'), m - .05, m + .05, 28.9, 29.7, .13)
        w.face(stone('yellow'), m - .55, m, 28.85, 28.95, .13)
        tip = [w.p(.6, 30.6, .1), w.p(w.L - .6, 30.6, .1), w.p(m, 34, .1)]
        face(g, wall, *tip)
        for s in (-1, 1):
            e = m + s * (m - .35)
            lid = [w.p(e, 30.5, .3), w.p(m, 34.25, .3), w.p(m, 34.25, -2.6), w.p(e, 30.5, -.9)]
            face(g, sand, *(lid if s < 0 else lid[::-1]))
            edge = [w.p(e, 30.25, .3), w.p(m, 34, .3), w.p(m, 34.25, .3), w.p(e, 30.5, .3)]
            face(g, sand, *(edge if s < 0 else edge[::-1]))
        turning(g, sand, *(c + (a - c) * .9), [(.55, 30.9), (.55, 32.2), (.7, 32.3), (.02, 34.3)], 6, False)
    turning(g, pale, *c, [(3.15, 30.9), (2.55, 33.5), (.12, 43.2)], 8, False)
    turning(g, dark, *c, [(.14, 43.1), (.22, 43.4), (.05, 43.7), (.04, 45)], 6)


def details(h, record):
    special = {'Ludwigsburger Straße 9': villa_siegel, 'Ludwigsburger Straße 68': house_68, 'Emil-Schuler-Platz 1': town_hall, 'Unterländer Straße 15': pauluskirche}.get(h['address'])
    if special:
        special(record['g'])


def build(name, title, cameras):
    street(name, title, specs, details, cameras, SURVEY)
