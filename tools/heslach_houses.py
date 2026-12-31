"""Looks of the houses beside the U1 and U14 from Vaihingen through Heslach to Marienplatz.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
The houses listed by address follow photographs; the paint and ornament of the others are plausible guesses in the manner of their street.
"""
import math

import filder_houses
from filder_houses import SURVEY, home, office
from landmark_building import face, pick
from street_houses import stone, street

WIN, CAP, PED, SEG, ARCH, SHUT = 'Window', 'Window cap', 'Window pediment', 'Window segment', 'Window arch', 'Window shutters'
BRICKS = ('ochre', 'orange', 'brick', 'ochre', 'sand', 'orange', 'light', 'cream', 'pink', 'yellow', 'brick', 'light')
ROWS = ((WIN, CAP, CAP, WIN), (WIN, PED, CAP, WIN), (ARCH, CAP, SEG, WIN), (WIN, SEG, WIN, WIN), (ARCH, PED, CAP, CAP, WIN))


def town(wall, **more):
    return {**dict(use='old', town=True, wall=wall, base='sand', trim='sand', win=(WIN, CAP, CAP, WIN), courses=True, storey=3.5, portal=True, plinth='plinth'), **more}


def plain(wall='white', **more):
    return dict(use='home', town=True, wall=wall, **{'trim': 'white', 'storey': 2.9, 'balcony': False, **more})


def country(wall='light', **more):                                             # turn-of-the-century workers' houses: stone foot, shutters
    return {**dict(use='old', town=True, wall=wall, base='sand', trim='sand', win=(WIN, SHUT), storey=3.2, plinth='concrete'), **more}


B = {                                                                          # Böblinger Straße by number
    '3': plain(), '5': plain('cream'), '7': town('ochre'), '9': plain(), '11': town('pink', win=(WIN, WIN, PED, PED, WIN)), '13': town('brick', win=(WIN, WIN, PED, PED, WIN)),
    '15': town('light'), '17': town('orange', win=(WIN, WIN, SEG, PED, WIN)), '19': town('ochre', base='concrete', win=(WIN, WIN, SEG, WIN)),
    '21': town('ochre', base='cream', trim='cream', erker=(.5,), erkerwall='cream', win=(ARCH, WIN, WIN, WIN)), '25': plain('cream'),
    '27A': town('light', base='light', trim='light', win=(WIN, CAP, PED, WIN)), '27B': town('light', base='light', trim='light', win=(WIN, CAP, CAP, WIN)),
    '29A': plain(), '29B': plain(), '33': plain(), '31': town('orange', base='brick', win=(ARCH, WIN, SEG, WIN)), '35': plain('cream'), '39': plain(),
    '41': town('sand', trim='light', win=(WIN, CAP, SEG, CAP, WIN)), '43': town('brown', base='brown', erker=(.72,), gable=(.72,)),
    '45': town('brick', base='light', win=(WIN, CAP, SEG, WIN), portal=True), '49': town('brick'), '51': town('ochre', win=(ARCH, PED, CAP, WIN)),
    '55': town('brick', erker=(.5,), erkerwall='sand', win=(ARCH, CAP, SEG, WIN), dormer='Dormer', cover='tiles'), '57': plain('cream'),
    '63': town('ochre', erker=(.5,), erkerwall='sand', win=(WIN, PED, PED, WIN)),
    '8': office('white', trim='white', band='concrete'), '10A': town('brown', base='brown', erker=(.3,), gable=(.3,)), '10B': town('brown', base='brown', erker=(.7,), gable=(.7,)),
    '14': town('mint', trim='orange', base='mint'), '18': plain(), '20': town('yellow', erker=(.2, .8), win=(ARCH, SEG, CAP, WIN)), '22': town('light', erker=(.5,)),
    '24': town('cream', erker=(.13, .87), erkerwall='sand', win=(ARCH, WIN), gable=(.3,), cover='orange'), '36': office('white', band='dark'),
    '42': town('light', win=(WIN, WIN, WIN, ARCH)), '46': town('brick', base='brown', win=(WIN, PED, CAP, WIN)), '44': town('brick', win=(WIN, SEG, CAP, WIN)),
    '54': dict(use='home', town=True, wall='white', trim='white', win=SHUT, balcony=False), '52': town('orange', erker=(.5,), win=(ARCH, CAP, PED, CAP, WIN)),
    '56': town('orange', erker=(.13, .87), erkerwall='sand', gable=(.13, .87), win=(ARCH, SEG, CAP, WIN), side='light', cover='tiles'),
    '68': office('concrete', band='dark', trim='concrete'), '70': town('light', win=(WIN, WIN, CAP, WIN), storey=4.0), '72': town('light', win=(WIN, WIN, CAP, WIN), storey=4.0),
    '86': office('white', band=None), '92': office('white', band='concrete'),
    '128': dict(use='church', wall='light', trim='brown', plinth='sand', pitch=2.6, town=True),                                       # old engine house of the brewery
    '178': town('brick', gable=(.5,), dormer='Dormer', dormers=2, storey=3.7, win=(WIN, WIN), side='brick'),
    '181A': dict(town('pink', trim='white', base='pink', win=(ARCH, SHUT), storey=3.4), courses=False, shop=False), '181B': town('grey', base='grey', trim='light', erker=(.2,), win=(ARCH, CAP, WIN)),
    '181C': plain(), '183': town('yellow', win=(WIN, CAP, WIN)),
    '185': town('cream', gable=(.82,), win=(ARCH, WIN, WIN, WIN), storey=3.7), '187': town('ochre', base='ochre', trim='brick', gable=(.15, .85), gablepart='Gable plain', win=(ARCH, SEG, ARCH, WIN)),
    '189': town('brick', base='brick', trim='ochre', win=(ARCH, SEG, ARCH, WIN)), '211': town('orange', base='orange', trim='sand', win=(ARCH, WIN, WIN)),
    '223': country(), '225': country('cream'), '227': country(), '229': country(), '231': country('cream'), '233': country(), '235': country('cream'),
    '237': dict(use='home', wall='light', trim='white', cover='slate', balcony=False),                                               # lower station of the funicular
    '264/1': dict(use='works', wall='concrete', trim='concrete'), '264': office('concrete', trim='white'), '253': dict(use='works', wall='white', trim='white'),
}
OTHERS = {                                                                     # OSM ways
    44082177: town('cream', base='red', trim='brown', gable=(.5,), gablepart='Gable plain', win=(WIN, WIN, CAP, WIN), storey=3.5),                # Marienplatz 6
    42626344: plain('yellow'), 42626345: town('brick', erker=(.5,)), 124078681: town('ochre', win=(WIN, SEG, CAP, WIN)),
    97301591: dict(use='church', wall='white', trim='white'), 97301605: dict(use='church', wall='white', trim='white'),
    86253372: dict(use='works', wall='brick', trim='concrete'), 86253384: dict(use='works', wall='brick', trim='sand'), 86253394: dict(use='works', wall='brick', trim='concrete'),
    97301629: country(), 293657612: country('cream'), 293657613: country(), 292828467: country(gable=(.2, .8), gablepart='Gable plain'),
    42225043: office('white', band='concrete', shop=True), 44029267: office('concrete', band='dark', trim='white', shop=True), 42225060: home('white', balcony=False),
    42225044: office('white', band='concrete'), 261152260: office('white', band='dark'), 1494224144: office('white', band='dark', shop=True),
    44507237: office('white', band=None), 44526626: office('concrete', band='dark', shop=True),
}
STACK = {86253384: (159.9, 188.4, 45)}                                         # brewery chimney; its height is estimated


def specs(row):
    def look(h):
        road = 'Böblinger Straße '
        k, faces = pick(h['id'] % 7919), [r for p in h['parts'] for r in p['roofs']]
        top = max(p[2] for r in faces for p in r)
        level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
        if h['id'] in OTHERS or h['address'].startswith(road) and h['address'][len(road):] in B:
            spec = OTHERS.get(h['id']) or B[h['address'][len(road):]]
        elif h['id'] not in filder_houses.SPECIAL and not level and top > 11.5 and h['use'] in ('apartments', 'yes', 'house', 'residential') and pick(h['id'] % 1237, 1) < row:
            wall = BRICKS[int(k * 12)]
            spec = town(wall, trim='light' if wall in ('light', 'cream', 'sand') else 'sand', base='sand' if k * 40 % 1 < .7 else wall, win=ROWS[int(k * 50) % 5],
                        erker=(.5,) if pick(h['id'] % 613, 6) < .22 else (), gable=(.5,) if pick(h['id'] % 613, 7) < .12 else ())
        else:
            spec = dict(filder_houses.specs(h), town=True)
        return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec
    return look


def stack(h, record):
    if h['id'] in STACK:
        x, y, high = STACK[h['id']]
        g, wall, rim = record['g'], stone('brick'), stone('brown')
        ring = lambda r, z: [(x + r * math.cos(a * math.pi / 8), y + r * math.sin(a * math.pi / 8), z) for a in range(16)]
        levels = [(2.1, -1), (1.45, high - 2), (1.8, high - 1.6), (1.8, high - .5), (1.45, high)]
        for (r, z), (s, t) in zip(levels, levels[1:]):
            a, b = ring(r, z), ring(s, t)
            for i in range(16):
                j = (i + 1) % 16
                face(g, wall if z < high - 2 else rim, a[i], a[j], b[j], b[i])
        face(g, rim, *ring(1.45, high))


def build(name, title, row, cameras):
    street(name, title, specs(row), stack, cameras, SURVEY)
