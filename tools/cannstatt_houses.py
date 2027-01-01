"""Looks of the houses beside the Stadtbahn in Bad Cannstatt, from Mercedesstraße to Uff-Kirchhof and to the Kursaal.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
The houses listed by address follow photographs; the paint and ornament of the others are plausible guesses in the manner of their street.
"""
import math

import filder_houses
from filder_houses import SURVEY, office
from heslach_houses import ARCH, CAP, PED, ROWS, SEG, SHUT, WIN, plain, town
from landmark_building import Wall, disc, face, pick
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
OTHERS = {                                                                     # OSM ways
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
    for road, known in (('König-Karl-Straße ', K), ('Waiblinger Straße ', W)):
        if address.startswith(road):
            listed = listed or known.get(address[len(road):])
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    tall = (top - (0 if level else 3.5)) / (h['levels'] or max(3, round(top / 3.7)))  # high storeys give the houses from before 1914 away
    if listed:
        spec = listed
    elif h['use'] in ('apartments', 'yes', 'house', 'kindergarten') and top > 11.5 and area < 450 and tall > (3.9 if level else 3.4):
        k, wall = pick(h['id'] % 7919), STONES[int(pick(h['id'] % 7919) * 12)]
        spec = town(wall, trim='light' if wall in ('light', 'cream', 'sand', 'grey') else 'sand', base='sand' if k * 40 % 1 < .6 else wall, win=ROWS[int(k * 50) % 5],
                    side='cream' if k * 70 % 1 < .5 else wall, erker=(.5,) if pick(h['id'] % 613, 6) < .16 else (), gable=(.5,) if not level and pick(h['id'] % 613, 7) < .1 else ())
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


def spire(g, roof, tip, centre, profile, n):
    ring = lambda r, z: [(centre[0] + r * math.cos((i + .5) * math.tau / n), centre[1] + r * math.sin((i + .5) * math.tau / n), z) for i in range(n)]
    for (r, z), (s, t) in zip(profile, profile[1:]):
        a, b = ring(r, z), ring(s, t)
        for i in range(n):
            j = (i + 1) % n
            face(g, roof if r > .3 else tip, *((a[i], a[j], b[j], b[i]) if s else (a[i], a[j], b[i])))


def build(name, title, cameras):
    street(name, title, specs, lutherkirche, cameras, SURVEY)
