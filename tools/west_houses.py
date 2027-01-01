"""Looks of the houses beside the Stadtbahn in Stuttgart-West, from Berliner Platz to Vogelsang and to Hölderlinplatz.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
The houses listed by address follow photographs; the paint and ornament of the others are plausible guesses in the manner of their street.
"""
import math

import filder_houses
from cannstatt_houses import spire
from filder_houses import SURVEY, office
from heslach_houses import ARCH, CAP, PED, ROWS, SEG, SHUT, WIN, plain, town
from landmark_building import Wall, disc, face, flat, pick, turning
from street_houses import put, roofing, stone, street

STONES = ('sand', 'sand', 'light', 'ochre', 'sand', 'brick', 'light', 'cream', 'brown', 'orange', 'yellow', 'grey')
PLAIN = 'Window plain'

KNOWN = {
    'Schloßstraße 53C': dict(use='old', wall='sand', base='plinth', trim='sand', win=(WIN, WIN, WIN, WIN, ARCH), storey=4.5, pitch=2.9, courses=True, cover='orange', dormer='Skylight', shop=False),
    'Schloßstraße 60': town('sand', base='sand', erker=(.2,), gable=(.2,), win=(WIN, SEG, SEG, WIN, ARCH), dormer='Dormer'),
    'Schloßstraße 81': town('yellow', base='plinth', erker=(.5,), erkerwall='sand', gable=(.5,), win=(WIN, WIN, SEG, CAP, WIN), cover='brown'),
    'Schloßstraße 83': town('orange', base='plinth', erker=(.82,), erkerwall='sand', win=(WIN, PED, CAP, CAP, WIN), side='sand', cover='brown', dormer='Dormer flat'),
    'Schloßstraße 85': town('grey', base='sand', trim='light', erker=(.5,), win=(WIN, CAP, SEG, CAP, WIN), shop=True, side='sand', dormer='Dormer flat'),
    'Schloßstraße 91': dict(use='old', wall='light', base='plinth', trim='sand', win=(WIN, WIN), storey=4.1, pitch=3, courses=True),
    'Schloßstraße 70': office('white', band='concrete', trim='concrete', shop=True),
    'Bebelstraße 15': dict(use='old', wall='orange', base='plinth', trim='sand', win=(ARCH, WIN), storey=4.2, courses=True),
    'Bebelstraße 17': dict(use='old', wall='orange', base='plinth', trim='sand', win=(ARCH, WIN, WIN, ARCH), storey=4.4, courses=True),
    'Bebelstraße 21': town('orange', base='cream', erker=(.84,), erkerwall='sand', gable=(.66,), win=(WIN, WIN, ARCH, ARCH), side='ochre', shop=True),
    'Bebelstraße 23': town('grey', base='sand', trim='light', win=(WIN, PED, WIN, SEG), side='ochre', shop=True, cover='brown'),
    'Bebelstraße 22': office('red', band=None, trim='dark', storey=3.5), 'Bebelstraße 26': dict(use='works', wall='white', trim='concrete'),
    'Bebelstraße 28': dict(use='old', wall='cream', base='sand', trim='sand', win=(WIN, WIN), storey=4.2, cover='tiles', courses=True),
    'Bebelstraße 32': town('light', base='light', erker=(.1, .9), win=(WIN, WIN, CAP, CAP, WIN), cover='orange'),
    'Bebelstraße 36': town('light', base='sand', trim='light', erker=(.75,), gable=(.75,), win=(ARCH, WIN, CAP, CAP, WIN), cover='orange', dormer='Dormer', shop=True),
    'Bebelstraße 48': dict(use='old', wall='red', trim='white', win=PLAIN, storey=3.9, pitch=2.1, eaves='metal', portal=False),
    'Bebelstraße 54A': town('white', base='cream', trim='sand', erker=(.15,), erkerwall='sand', win=(ARCH, PLAIN, WIN, WIN), cover='tiles', dormer='Dormer'),
    'Bebelstraße 54B': town('white', base='cream', trim='sand', erker=(.85,), erkerwall='sand', win=(ARCH, PLAIN, WIN, WIN), cover='tiles', dormer='Dormer'),
    'Bebelstraße 55': town('yellow', base='ochre', trim='ochre', win=(ARCH, PLAIN), side='yellow', cover='tiles', dormer='Dormer'),
    'Bebelstraße 56': town('cream', base='sand', trim='sand', erker=(.1, .9), erkerwall='sand', win=(SEG, PLAIN), cover='tiles', dormer='Dormer'),
    'Bebelstraße 57': town('white', base='sand', win=(ARCH, WIN)), 'Bebelstraße 59': town('cream', base='sand', trim='sand', win=(ARCH, WIN), erker=(.5,), dormer='Dormer'),
    'Bebelstraße 58': town('white', base='sand', trim='sand', erker=(.12,), erkerwall='sand', gable=(.3,), win=(ARCH, SHUT, SHUT, WIN), cover='tiles', dormer='Dormer'),
    'Bebelstraße 60': town('red', base='sand', trim='sand', erker=(.62,), erkerwall='red', win=(ARCH, ARCH, WIN, WIN, ARCH), side='brown', cover='slate', shop=False),
    'Bebelstraße 61': town('pink', base='sand', trim='pink', erker=(.5,), win=(ARCH, WIN), dormer='Dormer'),
    'Bebelstraße 62': town('brick', base='sand', win=(ARCH, WIN)), 'Bebelstraße 64': town('sand', base='sand', erker=(.8,), win=(ARCH, WIN)), 'Bebelstraße 66': town('brown', base='brown', trim='sand'),
    'Bebelstraße 63': town('ochre', base='ochre', trim='yellow', erker=(.15, .85), erkerwall='ochre', win=(ARCH, WIN), dormer='Dormer', side='ochre'),
    'Bebelstraße 65': town('sand', base='sand', erker=(.3,), win=(ARCH, WIN), dormer='Dormer'), 'Bebelstraße 67': town('sand', base='sand', erker=(.3, .7), win=(WIN, WIN), side='sand'),
    'Bebelstraße 68': town('yellow', base='sand', trim='sand', erker=(.13, .87), erkerwall='sand', win=(WIN, WIN), side='brown', cover='brown', dormer='Dormer flat', dormers=2),
    'Bebelstraße 73': town('sand', base='sand', trim='brown', erker=(.3, .75), win=(WIN, WIN), side='sand', dormer='Dormer'),
    'Claudiusstraße 13': town('sand', base='sand', erker=(.5,), win=(WIN, WIN), dormer='Dormer'), 'Claudiusstraße 12': town('cream', base='sand', trim='sand', erker=(.3,), win=(ARCH, WIN), dormer='Dormer'),
    'Bebelstraße 75': town('light', base='grey', trim='light', erker=(.36, .62), erkerwall='sand', gable=(.49,), win=(ARCH, SEG, SEG, WIN, WIN), cover='brown'),
    'Bebelstraße 77': town('light', base='brown', trim='brown', erker=(.14, .86), erkerwall='sand', win=(WIN, WIN), cover='slate', dormer='Skylight', dormers=5),
    'Arndtstraße 36': town('sand', base='sand', erker=(.3, .7), win=(SEG, WIN), side='yellow'), 'Arndtstraße 37': town('yellow', base='sand', erker=(.5,), win=(WIN, WIN), dormer='Dormer'),
    'Arndtstraße 39': town('mint', base='ochre', trim='ochre', erker=(.5,), erkerwall='mint', win=(ARCH, WIN), side='mint', shop=True, dormer='Dormer'),
    'Seidenstraße 20': dict(use='old', wall='red', trim='brown', win=(WIN, WIN, WIN, ARCH), storey=4.0, pitch=1.7, cover='metal', eaves='metal', dormer='Skylight', shop=False),
    'Seidenstraße 36': dict(office('red', band='red', trim='light', storey=4.9, shop=True), base='light', rim='dark'),
    'Seidenstraße 35': office('white', band='concrete', shop=True), 'Seidenstraße 23': dict(use='old', wall='cream', base='sand', trim='sand', win=PLAIN, storey=3.5, pitch=2.5),
    'Seidenstraße 39': dict(use='old', wall='cream', base='sand', trim='sand', win=PLAIN, storey=3.3, cover='tiles', dormer='Dormer'),
    'Seidenstraße 41': dict(use='church', wall='sand', trim='sand', plinth='sand', cover='tiles', eaves='brown', pitch=5),
    'Seidenstraße 43': dict(use='old', wall='light', base='sand', trim='sand', win=PLAIN, storey=3.6, pitch=2.6, cover='tiles', dormer='Dormer'),
    'Seidenstraße 69': dict(use='church', wall='red', trim='sand', plinth='light', cover='brown', eaves='copper', pitch=3.4),
    'Rosenberghöfe': office('white', band=None, trim='concrete', storey=3.5), 'Hegelstraße 51': office('concrete', band='dark', trim='dark', storey=3.0),
    'Hölderlinplatz 2A': town('light', base='light', trim='light', erker=(.6,), gable=(.2,), win=(WIN, WIN, SEG, WIN), shop=True, dormer='Dormer'),
    'Hölderlinplatz 2B': town('light', base='sand', trim='sand', erker=(.3, .75), win=(WIN, WIN), cover='slate', dormer='Dormer'),
    'Hölderlinplatz 4': town('ochre', base='sand', trim='sand', erker=(.5,), gable=(.5,), gablepart='Gable plain', win=(WIN, WIN), cover='tiles', shop=True),
    'Hölderlinplatz 6': town('sand', base='sand', erker=(.3,), win=(WIN, ARCH, WIN), balconies=((.5, 2, 'stone'),), dormer='Dormer', shop=True),
    'Johannesstraße 102': town('brown', base='brown', trim='brown', win=(WIN, ARCH, WIN), balconies=((.5, 2, 'iron'),), shop=True),
    'Johannesstraße 96': town('brown', base='plinth', trim='sand', balconies=((.5, 2, 'iron'),)), 'Johannesstraße 98': town('sand', erker=(.5,)), 'Johannesstraße 100': town('sand', erker=(.3,), gable=(.3,)),
    'Hölderlinstraße 42': town('sand', base='sand', erker=(.12,), win=(WIN, CAP, CAP, WIN, WIN), cover='tiles', dormer='Dormer'),
    'Hölderlinstraße 51': town('light', base='sand', trim='light', erker=(.12, .88), win=(WIN, WIN), cover='brown', dormer='Dormer'),
    'Hölderlinstraße 57': town('sand', base='sand', erker=(.5,), gable=(.5,), win=(WIN, WIN), shop=True, side='sand'),
    'Hölderlinstraße 60': town('light', base='grey', trim='sand', erker=(.35,), win=(ARCH, SEG, CAP, CAP, WIN), side='ochre', shop=True),
    'Hölderlinstraße 62': town('light', base='grey', trim='sand', erker=(.5,), win=(ARCH, SEG, CAP, WIN), side='ochre', cover='tiles'),
    'Hölderlinstraße 64': town('sand', base='sand', erker=(.3, .8), gable=(.5,), win=(WIN, WIN), side='sand', cover='orange', dormer='Dormer', shop=True),
}
OTHERS = {                                                                     # OSM ways
    109330201: dict(use='old', wall='cream', base='cream', trim='sand', blank=True, rim='cream'),                                   # cloister walk of St. Fidelis; height estimated
    109330188: office('concrete', band='dark', trim='dark', shop=True), 35400952: office('concrete', band='dark', trim='concrete'),
    288759369: office('sand', band='brown', trim='concrete', storey=3.3, shop=True),                                                   # hotel
    3832333: office('ochre', band='ochre', trim='concrete', storey=3.5),                                                              # Diakonie-Klinikum, wings around the garden
    288717356: office('white', band='white', trim='concrete', storey=3.5, shop=True),                                                # its south wing; the OSM way is the garden's
    243863287: dict(use='old', wall='sand', base='sand', trim='light', win=(WIN, WIN, CAP, CAP, WIN), courses=True, storey=4.1, pitch=3.3, plinth='sand',
                    cover='orange', dormer='Dormer', nodoor=True),                                                                       # Wilhelm-Hospital; the OSM way is the outline of all wings
    488031327: plain('cream', shop=True), 488031328: plain('white', shop=True),
}


def specs(h):
    faces = [r for p in h['parts'] for r in p['roofs']]
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    tall = (top - (0 if level else 3.5)) / (h['levels'] or max(3, round(top / 3.7)))  # high storeys give the houses from before 1914 away
    spec = OTHERS.get(h['id']) or KNOWN.get(h['address'])
    if not spec and h['use'] in ('apartments', 'yes', 'house', 'residential') and top > 11.5 and area < 480 and tall > (3.9 if level else 3.35):
        k, seed = pick(h['id'] % 7919), h['id'] % 613
        wall = STONES[int(k * 12)]
        bays = pick(seed, 6)
        spec = town(wall, trim='light' if wall in ('light', 'cream', 'grey') else 'sand', base='sand' if k * 40 % 1 < .7 else 'plinth', win=ROWS[int(k * 50) % 5],
                    side='ochre' if k * 70 % 1 < .4 else 'sand' if k * 70 % 1 < .7 else wall, erkerwall='sand',
                    erker=(.5,) if bays < .2 else (.18, .82) if bays < .32 else (.25,) if bays < .45 else (), gable=(.25 if .32 < bays < .45 else .5,) if not level and pick(seed, 7) < .2 else ())
        if not spec['erker'] and pick(seed, 8) < .5:
            spec['balconies'] = ((.5, 1, 'stone' if k * 90 % 1 < .5 else 'iron'),)
    elif not spec:
        spec = dict(filder_houses.specs(h), town=True)
    return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec


def details(h, record):
    {288770567: russian_church, 109330216: st_fidelis, 109330201: cloister, 3832333: hospital_garden, 288717356: hospital_entrance, 243863287: wilhelm_hospital, 30054868: corner_dome}.get(h['id'], lambda g: None)(record['g'])


def onion(g, x, y, z, r, shaft=0):
    "green copper dome with a golden cross"
    turning(g, roofing('copper'), x, y, [(r * .72, z - shaft), (r * .72, z), (r * .95, z + r * .25), (r, z + r * .55), (r * .88, z + r * .95), (r * .5, z + r * 1.3),
                                         (r * .2, z + r * 1.6), (.06, z + r * 2.3)], 12)
    w, top = Wall(g, (x - 1, y), (x + 1, y)), z + r * 2.3
    w.box(stone('yellow'), .95, 1.05, top - .1, top + 2, -.05, .05)
    for half, at in ((.45, 1.35), (.25, 1.65)):
        w.box(stone('yellow'), 1 - half, 1 + half, top + at, top + at + .1, -.05, .05)


def russian_church(g):
    "St. Nicholas: corner tower over an open porch, belfry under a copper tent and the onion dome, which the survey leaves out; heights estimated from photographs."
    red, sand, light, dark = (stone(n) for n in ('red', 'sand', 'light', 'dark'))
    north, west, corner, size = (.33, .944), (-.944, .33), (-140.55, 324.72), 4.7
    at = lambda a, b: (corner[0] + north[0] * a + west[0] * b, corner[1] + north[1] * a + west[1] * b)
    square, middle = [at(0, 0), at(size, 0), at(size, size), at(0, size)], at(size / 2, size / 2)
    for i, (a, b) in enumerate(zip(square, square[1:] + square[:1])):
        w = Wall(g, a, b)
        w.face(red, 0, size, .4, 13.6)
        w.face(light, 0, size, .4, 2.2, .04)
        for z in (7.9, 10.1, 13.3):
            w.box(sand, -.12, size + .12, z, z + .35, 0, .2)
        if i in (0, 3):                                                        # open porch towards the junction
            disc(w, sand, size / 2, 5.2, 1.95, .05, 20)
            disc(w, dark, size / 2, 5.2, 1.5, .11, 20)
            w.face(dark, size / 2 - 1.5, size / 2 + 1.5, 2.2, 5.2, .09)
            for u in (.55, size - .55):
                turning(g, light, *w.p(u, 0, .12)[:2], [(.42, 2.2), (.3, 2.9), (.46, 3.7), (.3, 4.5), (.45, 5.2)], 8)
        for u in (size / 2 - .8, size / 2 + .8):                               # blind panels above the porch
            w.face(sand, u - .55, u + .55, 10.9, 12.6, .05)
            disc(w, dark, u, 11.8, .3, .08, 10)
    ring = lambda r, z: [(middle[0] + r * math.cos((i + .5) * math.tau / 8 + .336), middle[1] + r * math.sin((i + .5) * math.tau / 8 + .336), z) for i in range(8)]
    for a, b in zip(ring(2.25, 0), ring(2.25, 0)[1:] + ring(2.25, 0)[:1]):
        w = Wall(g, a[:2], b[:2])
        w.face(light, 0, w.L, 13.6, 18.2)
        w.face(dark, w.L / 2 - .5, w.L / 2 + .5, 14.5, 16.5, .03)
        disc(w, dark, w.L / 2, 16.5, .5, .05, 12)
        w.box(sand, 0, w.L, 14.0, 14.3, 0, .12)
        w.box(sand, 0, w.L, 17.9, 18.2, 0, .2)
    for a, b in zip(square, square[1:] + square[:1]):
        face(g, roofing('brown'), (*a, 13.65), (*b, 13.65), (*middle, 14.6))
    spire(g, roofing('copper'), roofing('copper'), middle, [(2.65, 18.1), (.5, 27), (.5, 27.8)], 8)
    onion(g, *middle, 27.8, .85)
    onion(g, -147.9, 334.4, 18, 3.3, 5)
    for a, b in (((-154.45, 333.75), (-154.45 + .33 * -1, 333.75 - .944)), ((-151.9, 341.0), (-155.0, 332.1))):
        w = Wall(g, a, b)
        if w.L < 3:
            continue
        for u, size_ in ((w.L / 2 - 1.5, .9), (w.L / 2, 1.15), (w.L / 2 + 1.5, .9)):
            put('Window arch', w, u, 11.3, 'sand', .15, .9, size_)
        w.box(sand, w.L / 2 - 2.6, w.L / 2 + 2.6, 10.7, 11.0, .1, .3)
        for k in range(9):                                                     # stone arch in the gable
            c, d = (math.pi * (k + e) / 9 for e in (0, 1))
            face(g, sand, *[w.p(w.L / 2 + r * math.cos(q), 12.0 + r * math.sin(q), .2) for r, q in ((2.75, c), (3.15, c), (3.15, d), (2.75, d))])
    track = Wall(g, (-154.9, 330.5), (-145.0, 327.0))
    track.box(sand, 0, track.L, 10.2, 10.5, 0, .3)


def st_fidelis(g):
    "Pilasters and arcade of the street front, and the stair turret beside the cloister."
    sand, dark = stone('sand'), stone('dark')
    w = Wall(g, (3.11, -11.83), (.69, -6.24))
    for u in (.25, 1.65, 3.05, 4.45, 5.85):
        w.box(sand, u - .22, u + .22, 3, 15.6, 0, .28)
    w.box(sand, -.1, w.L + .1, 15.6, 16.0, 0, .35)
    for u in (.95, 2.35, 3.75, 5.15):
        put('Window arch', w, u, 16.2, 'sand', .03, .8, 1)
    disc(w, dark, w.L / 2, 4.6, 1.7, .3, 18)
    w.face(dark, w.L / 2 - 1.7, w.L / 2 + 1.7, .4, 4.6, .32)
    x, y = 12.7, -29.0
    turning(g, sand, x, y, [(1.25, -.5), (1.25, 9.6), (1.5, 9.8)], 8, False)
    turning(g, roofing('copper'), x, y, [(1.6, 9.8), (1.0, 11.2), (.1, 15)], 8, False)


def cloister(g):
    "Tiled roof and the two archways of the low wall towards Seidenstraße."
    tiles, sand, dark = roofing('tiles'), stone('sand'), stone('dark')
    w = Wall(g, (15.89, -14.91), (6.26, 8.0))
    eave, ridge = lambda o: (w.p(-.1, 4.95, o), w.p(w.L - 1, 4.95, o)), (w.p(-.1, 6.1, -1.9), w.p(w.L - 1, 6.1, -1.9))
    (a, b), (c, d) = eave(.4), eave(-4.2)
    face(g, tiles, a, b, ridge[1], ridge[0])
    face(g, tiles, d, c, ridge[0], ridge[1])
    face(g, stone('cream'), a, ridge[0], c)
    face(g, stone('cream'), b, d, ridge[1])
    for u in (3, w.L - 4):
        for m, r, o in ((sand, 1.75, .05), (dark, 1.3, .1)):
            disc(w, m, u, 2.2, r, o, 18)
            w.face(m, u - r, u + r, .4, 2.2, o + .02)


def hospital(a, b):
    "point of the Diakonie-Klinikum, a metres along the north wing and b metres behind it"
    return -202.4 + a * .8895 - b * .457, 79.3 + a * .457 + b * .8895


def hospital_garden(g):
    "Lawn between the wings with its glazed walk, and the glass stair tower."
    lawn = [hospital(*p) for p in ((71, -57.5), (133, -57.5), (133, -15.8), (71, -15.8))]
    flat(g, roofing('green'), lawn, .6)
    walk = Wall(g, hospital(133, -57.5), hospital(71, -57.5))
    for k in range(20):
        walk.box(stone('white'), walk.L * k / 20, walk.L * k / 20 + .15, .5, 4.4, .1, .25)
    tower = Wall(g, hospital(71.1, -19.6), hospital(62.4, -19.6))
    tower.face(roofing('glass'), .2, tower.L - .2, .6, 26.5, .12)


def hospital_entrance(g):
    "Blank ochre end wall above the glazed ground floor, and the glass canopy of the main entrance."
    end = Wall(g, hospital(74.6, -69.7), hospital(74.6, -87.5))
    end.box(stone('ochre'), .1, end.L, 7.2, 23.9, 0, .45)
    street_side = Wall(g, hospital(74.6, -87.5), hospital(147.4, -87.5))
    street_side.box(stone('ochre'), 0, 9, 7.2, 23.9, 0, .25)
    for k in range(4):
        street_side.box(stone('dark'), 1, 8, 8.3 + k * 3.9, 10.3 + k * 3.9, .2, .3)
    a, b = hospital(74, -73), hospital(74, -84)
    canopy = Wall(g, a, b)
    canopy.box(roofing('glass'), 0, canopy.L, 4.5, 4.62, .2, 11)
    for u in (1.5, canopy.L - 1.5):
        for o in (2, 9):
            canopy.box(stone('concrete'), u - .1, u + .1, 0, 4.5, o, o + .2)


def wilhelm_hospital(g):
    "Columned porch in the middle, gables on the corner bays and the dormers between them."
    light, sand = stone('light'), stone('sand')
    front = Wall(g, hospital(11.6, -85.6), hospital(29.1, -85.6))
    m = front.L / 2
    front.box(sand, m - 4.6, m + 4.6, -1, 3.6, 0, 4)
    front.box(light, m - 4.8, m + 4.8, 8.2, 8.9, 0, 4.2)
    front.face(stone('dark'), m - 1.3, m + 1.3, 3.7, 7.2, .12)
    for u in (-4.2, -2.6, 2.6, 4.2):
        x, y, _ = front.p(m + u, 0, 3.6)
        turning(g, light, x, y, [(.42, 3.6), (.34, 4), (.3, 7.6), (.45, 8.2)], 10)
    for k in range(13):
        front.box(light, m - 4.6 + k * .75, m - 4.4 + k * .75, 8.9, 9.7, 3.9, 4.1)
    front.box(light, m - 4.8, m + 4.8, 9.7, 9.9, 3.8, 4.2)
    front.box(light, -.2, front.L + .2, 20.5, 21, 0, .35)
    roof = Wall(g, hospital(-16.9, -85.1), hospital(58.2, -85.1))
    for u in (12, 15.5, 19, 22.5, 26, 49.5, 53, 56.5, 60, 63.5):
        put('Dormer', roof, u, 21.8, 'sand', -1.5)
    for a, b, c, d in ((-13.9, -87.5, -9.6, -87.6), (50.9, -88.5, 55.3, -88.5)):
        bay = Wall(g, hospital(a, b), hospital(c, d))
        put('Gable', bay, bay.L / 2, 21, 'sand', .05)


def corner_dome(g):
    "Rounded corner bay of Bebelstraße 36 with its little dome."
    wall, trim, centre, n = stone('light'), stone('sand'), (143.7, 14.7), 10
    turning(g, wall, *centre, [(.3, 3.6), (1.55, 4.8), (1.55, 23.6)], n, False)
    for z in (4.7, 8.6, 12.6, 16.6, 20.5, 23.4):
        turning(g, trim, *centre, [(1.55, z), (1.72, z + .05), (1.72, z + .3), (1.55, z + .35)], n, False)
    turning(g, roofing('copper'), *centre, [(1.75, 23.8), (1.7, 24.8), (1.2, 25.8), (.5, 26.4), (.5, 27), (.15, 27.6), (.03, 29)], n)
    for k in range(5, 8):
        t = (k + .5) * math.tau / n
        out, side = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        p = [(centre[0] + out[0] * 1.48 + side[0] * s, centre[1] + out[1] * 1.48 + side[1] * s) for s in (-.48, .48)]
        w = Wall(g, *p)
        for z in (5.5, 9.5, 13.5, 17.4, 21):
            put('Window', w, w.L / 2, z, 'sand', .02, .6, .95)


def build(name, title, cameras):
    street(name, title, specs, details, cameras, SURVEY)
