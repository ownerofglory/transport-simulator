"""Looks of the houses beside the Stadtbahn in Bad Cannstatt, from Mercedesstraße to Uff-Kirchhof, to the Kursaal and on to Obere Ziegelei.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
The houses listed by address follow photographs; the paint and ornament of the others are plausible guesses in the manner of their street.
"""
import math

import filder_houses
from filder_houses import SURVEY, office
from heslach_houses import ARCH, CAP, PED, ROWS, SEG, SHUT, WIN, plain, town
from landmark_building import Wall, disc, face, pick, turning
from street_houses import put, roofing, stone, street

STONES = ('sand', 'light', 'sand', 'orange', 'ochre', 'brick', 'light', 'cream', 'sand', 'pink', 'yellow', 'grey')


def terrace(**more):                                                           # rough stone terrace of the 1920s
    return dict(use='home', town=True, wall='rubble', trim='sand', win=SHUT, balcony=False, dormer='Skylight', **more)


K = {                                                                          # König-Karl-Straße by number
    '7': town('sand', cover='brown', dormer='Dormer', win=(WIN, SEG, CAP, WIN)),
    '10': town('light', base='light', cover='brown', dormer='Dormer', win=(WIN, PED, CAP, WIN), balconies=((.5, 1, 'stone'),)),
    '12': town('orange', win=(WIN, PED, CAP, WIN), balconies=((.5, 1, 'stone'),)), '13': town('sand', side='cream', win=(WIN, CAP, WIN), balconies=((.5, 1, 'iron'),)),
    '14': town('cream', base='plinth', win=(ARCH, WIN, WIN), balconies=((.5, 1, 'stone'),)), '16': town('brick', win=(WIN, PED, CAP, WIN), shop=True, balconies=((.5, 1, 'stone'),)),
    '27': town('sand', side='sand', shop=False), '29': town('light', base='brown', trim='brown', win=(WIN, PED, CAP, WIN), balconies=((.2, 1, 'stone'),)),
    '30': town('light', base='light', trim='light', win=(ARCH, PED, CAP, WIN), gable=(.5,), gablepart='Gable plain', balconies=((.5, 1, 'iron'),)),
    '31': town('light', base='ochre', win=(WIN, PED, CAP, WIN), balconies=((.8, 1, 'stone'),)), '32': plain('pink'),
    '35': town('white', base='ochre', side='cream', win=(WIN, PED, CAP, WIN), shop=True),
    '38': town('sand', side='cream', win=(WIN, CAP, CAP, WIN), balconies=((.5, 1, 'stone'),)), '42': town('ochre', base='ochre', trim='ochre', balconies=((.5, 1, 'iron'),)),
    '61': office('sand', band='red', trim='sand', shop=True), '69': office('sand', band='red', trim='sand'), '78': office('white', trim='white', band='concrete', cover='metal'),
    '81': plain(), '87': town('sand', erker=(.5,), cover='tiles', win=(WIN, PED, CAP, CAP, WIN), dormer='Dormer'),
}
W = {                                                                          # Waiblinger Straße by number
    '7': office('white', band='concrete', shop=True), '9': office('white', band='concrete', shop=True), '12': office('concrete', band='dark', trim='white', shop=True),
    '34': town('orange', side='orange', dormer='Dormer'),
    '36': town('light', base='purple', trim='sand', win=(ARCH, PED, SEG, CAP, WIN), gable=(.22,), side='ochre', cover='slate', dormer='Dormer'),
    '38': town('brick', erker=(.17,), erkerwall='sand', gable=(.17,), side='ochre', cover='tiles', dormer='Dormer', shop=True, win=(WIN, WIN)),
    '46': terrace(cover='tiles', crossgable=(2.4, 3.5, 1), shop=True), '48': terrace(cover='slate', shop=True, crossgable=(2.4, 3.5, 1)),
    '50': dict(use='church', wall='orange', trim='sand', cover='slate', eaves='slate', pitch=4.6, plinth='sand'),
}
S = {                                                                          # Schmidener Straße by number
    '86': town('grey', base='sand', trim='light', gable=(.5,), gablepart='Gable plain', win=(WIN, WIN)), '88': town('light', base='sand', win=(WIN, CAP, CAP, WIN), cover='slate'),
    '90': town('sand', erker=(.5,), win=(WIN, SEG, WIN), cover='orange'), '92': town('grey', base='light', trim='light', win=(WIN, WIN), cover='brown', dormer='Dormer'),
    '94': town('light', base='sand', gable=(.5,), gablepart='Gable plain', win=(WIN, CAP, WIN)), '96': town('brown', base='brown', trim='sand', win=(WIN, SEG, WIN), cover='slate'),
    '98': town('blue', base='yellow', trim='orange', win=(WIN, SEG, WIN), side='cream', shop=True), '102': town('light', base='sand', trim='sand', win=(WIN, CAP, CAP, WIN), side='cream', shop=True),
    '106': dict(use='old', town=True, wall='cream', base='light', trim='cream', win=WIN, storey=3.5, dormer='Dormer', cover='brown', shop=True),
    '108': town('orange', base='light', trim='sand', win=(WIN, WIN), dormer='Dormer'), '110': plain('cream'), '112': plain(), '114': plain(), '116': plain('light', shop=True),
    '164': plain('mint'), '166': plain(), '168': plain('blue'), '169': plain('cream', dormer='Dormer', dormers=4), '171': plain('cream', dormer='Dormer', dormers=5),
    '173': plain('cream', dormer='Dormer', dormers=5), '175': plain('pink', shop=True), '182': plain('light'), '184': plain('brick', base='light', shop=True),
    '174A': plain('cream'), '174B': plain('white'), '174C': plain('cream'), '174D': plain('white'),
}
OTHERS = {                                                                     # OSM ways
    1263879947: office('white', band='dark', trim='concrete', storey=3.3, shop=True),                                                  # hotel
    958947740: terrace(cover='tiles', shop=True, crossgable=(2.4, 3.5, 1)), 222603834: terrace(cover='brown', crossgable=(2.4, 3.5, 1)), 222603835: terrace(cover='brown', crossgable=(2.4, 3.5, 1)),
    958947739: terrace(cover='brown', crossgable=(2.4, 3.5, 1)), 958947738: terrace(cover='brown', crossgable=(2.4, 3.5, 1)),
    111185694: office('white', band='concrete', shop=True), 107959979: office('concrete', band='dark', trim='white', shop=True), 958961074: office('concrete', band='dark', trim='white', shop=True),
    347301134: office('sand', trim='red', band=None, shop=True), 347301135: office('sand', trim='red', band=None, shop=True),
    136306027: town('sand', erker=(.5,), cover='brown', dormer='Dormer', win=(WIN, SEG, CAP, WIN)),                                       # Nauheimer Straße 37
    14614902: dict(use='office', wall='white', trim='white', storey=3.8, pitch=2.2, shop=False),                          # Mineralbad Cannstatt
}


def specs(h):
    address, faces = h['address'], [r for p in h['parts'] for r in p['roofs']]
    listed = OTHERS.get(h['id'])
    if h['id'] == 14614902:                                                    # the hall of the mineral bath slopes down under glass
        h['parts'] = [dict(roofs=[r], walls=[] if i else p['walls'], cover='gravel' if max(q[2] for q in r) - min(q[2] for q in r) < .3 else 'glass' if max(q[1] for q in r) < 395 else 'metal')
                      for p in h['parts'] for i, r in enumerate(p['roofs'])]
    for road, known in (('König-Karl-Straße ', K), ('Waiblinger Straße ', W), ('Schmidener Straße ', S)):
        if address.startswith(road):
            listed = listed or known.get(address[len(road):])
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    tall = (top - (0 if level else 3.5)) / (h['levels'] or max(3, round(top / 3.7)))  # high storeys give the houses from before 1914 away
    if listed:
        spec = listed
    elif address.startswith('Ortelsburger'):                                   # estate between the wars
        spec = plain(('cream', 'light', 'yellow')[h['id'] % 3], win=SHUT)
    elif h['use'] in ('apartments', 'yes', 'house', 'kindergarten') and top > 11.5 and area < 450 and tall > (3.9 if level else 3.4):
        k, wall = pick(h['id'] % 7919), STONES[int(pick(h['id'] % 7919) * 12)]
        spec = town(wall, trim='light' if wall in ('light', 'cream', 'sand', 'grey') else 'sand', base='sand' if k * 40 % 1 < .6 else wall, win=ROWS[int(k * 50) % 5],
                    side='cream' if k * 70 % 1 < .5 else wall, erker=(.5,) if pick(h['id'] % 613, 6) < .16 else (), gable=(.5,) if not level and pick(h['id'] % 613, 7) < .1 else ())
        if h['levels'] == 3 and address.startswith(('Schmidener', 'Teinacher', 'Sichel', 'Niedernauer', 'Flur')):   # no window caps under these low eaves
            spec['win'] = (*spec['win'][:2], WIN)
        if not spec['erker'] and pick(h['id'] % 613, 8) < .5:
            spec['balconies'] = ((.5, 1, 'stone' if k * 90 % 1 < .5 else 'iron'),)
    else:
        spec = dict(filder_houses.specs(h), town=True)
    return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec


def lutherkirche(h, record):
    "Tower and rose window, which the survey leaves out; heights estimated from photographs."
    if h['id'] != 109928073:
        return
    g, brick, sand, slate, dark = record['g'], stone('orange'), stone('sand'), roofing('slate'), stone('dark')
    along, back, corner, size = (.963, .27), (.27, -.963), (223.9, 58.9), 7.0      # from the north-east corner, square to the street front
    at = lambda a, b: (corner[0] - along[0] * a + back[0] * b, corner[1] - along[1] * a + back[1] * b)
    middle = at(size / 2, size / 2)
    square = [at(0, 0), at(size, 0), at(size, size), at(0, size)]
    for a, b in zip(square, square[1:] + square[:1]):
        w = Wall(g, a, b)
        w.face(brick, 0, size, 8, 26)
        w.face(sand, 0, size, .4, 8, .02)
        w.face(brick, 1, size - 1, 1.6, 7.6, .04)
        for z in (8, 14.5, 20):
            w.box(sand, 0, size, z - .18, z + .18, 0, .16)
        for u in (0, size - .8):
            w.box(sand, u, u + .8, .4, 26, 0, .22)
        for u in (size / 2 - 1.15, size / 2 + 1.15):
            put('Window arch', w, u, 20.7, 'sand', .02, 1.5, 1.75)
            put('Window arch', w, u, 11, 'sand', .02, .7, 1.2)
        face(g, sand, w.p(-.1, 26, .1), w.p(size + .1, 26, .1), w.p(size / 2, 31, .1))
        face(g, slate, w.p(-.1, 26, .1), w.p(size / 2, 31, .1), w.p(size / 2, 31, -size / 2))
        face(g, slate, w.p(size / 2, 31, .1), w.p(size + .1, 26, .1), w.p(size / 2, 31, -size / 2))
        disc(w, dark, size / 2, 27.8, 1.0, .16)
    spire(g, slate, sand, middle, [(2.95, 27.6), (1.5, 38), (1.75, 38.4), (1.2, 40), (.25, 47), (.32, 47.4), (0, 49)], 8)
    for p in square:
        q = [m + (c - m) * .93 for c, m in zip(p, middle)]
        spire(g, slate, sand, q, [(.7, 25), (.7, 28.5), (0, 34)], 6)
    w = Wall(g, (212.28, 55.28), (207.33, 54.03))
    disc(w, sand, w.L / 2, 11.5, 2.6, .18, 20)
    disc(w, dark, w.L / 2, 11.5, 2.15, .22, 20)
    for k in range(6):                                                         # tracery
        c, s = math.cos(k * math.pi / 6), math.sin(k * math.pi / 6)
        a, b = (w.L / 2 - c * 2.15, 11.5 - s * 2.15), (w.L / 2 + c * 2.15, 11.5 + s * 2.15)
        face(g, sand, *[w.p(u + dx * s * .08, z - dx * c * .08, .25) for (u, z), dx in ((a, 1), (b, 1), (b, -1), (a, -1))])


def corner_tower(h, record):
    "Round corner of Schmidener Straße 102 under its zinc dome; the survey leaves it out, heights estimated from a photograph."
    if h['id'] != 140668753:
        return
    g, n, r, centre = record['g'], 12, 1.9, (326.9, 165.1)
    wall, trim, zinc = stone('light'), stone('sand'), roofing('metal')
    turning(g, wall, *centre, [(.4, 3.4), (r, 4.5), (r, 18.6)], n, False)
    for z in (4.4, 7.8, 11.2, 14.6, 18.2):
        turning(g, trim, *centre, [(r, z), (r + .16, z + .05), (r + .16, z + .3), (r, z + .35)], n, False)
    turning(g, zinc, *centre, [(r + .35, 18.55), (r + .25, 19.1), (r + .1, 20.4), (r * .75, 21.9), (r * .35, 22.9), (.5, 23.1), (.5, 24.4), (.65, 24.5), (.2, 25.3), (.03, 26.6)], n)
    for k in range(n):
        t = (k + .5) * math.tau / n
        if math.sin(t) < .1:
            continue
        x, y, c, d = centre[0] + math.cos(t) * r * .966, centre[1] + math.sin(t) * r * .966, -math.sin(t) * .48, math.cos(t) * .48
        w = Wall(g, (x - c, y - d), (x + c, y + d))
        for z in (5.3, 8.7, 12.1, 15.4) if k % 2 else ():
            put('Window', w, w.L / 2, z, 'sand', .02, .62, .95)


def pavilion(h, record):
    "Glass front of the rounded shop beside Schmidener Straße 169."
    if h['id'] != 144448670:
        return
    ring = record['ring']
    for a, b in zip(ring, ring[1:] + ring[:1]):
        w = Wall(record['g'], a, b)
        if max(a[0], b[0]) < 90.4 and min(a[1], b[1]) < 66.5 and w.n.y < .35:
            w.face(roofing('glass'), .04, w.L - .04, 1.1, 3.9, .05)
            for u in (0, w.L):
                w.box(stone('white'), u - .05, u + .05, 1.1, 3.9, 0, .1)


def details(h, record):
    for add in (lutherkirche, corner_tower, pavilion):
        add(h, record)


def spire(g, roof, tip, centre, profile, n):
    ring = lambda r, z: [(centre[0] + r * math.cos((i + .5) * math.tau / n), centre[1] + r * math.sin((i + .5) * math.tau / n), z) for i in range(n)]
    for (r, z), (s, t) in zip(profile, profile[1:]):
        a, b = ring(r, z), ring(s, t)
        for i in range(n):
            j = (i + 1) % n
            face(g, roof if r > .3 else tip, *((a[i], a[j], b[j], b[i]) if s else (a[i], a[j], b[i])))


def build(name, title, cameras):
    street(name, title, specs, details, cameras, SURVEY)
