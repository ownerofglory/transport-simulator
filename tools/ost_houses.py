"""Looks of the houses beside the U4 and U9 in Stuttgart-Ost, from Stöckach through Ostheim to Gaisburg.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
The houses listed by address follow photographs; the paint and ornament of the others are plausible guesses in the manner of their street.
"""
import json

import filder_houses
from filder_houses import SURVEY, home, office
from heslach_houses import ARCH, CAP, PED, ROWS, SEG, SHUT, WIN, plain, town
from landmark_building import ROOT, Wall, pick
from street_houses import PLINTH, faces_track, put, stone, street

STONES = ('ochre', 'sand', 'orange', 'brick', 'light', 'ochre', 'sand', 'orange', 'cream', 'brick', 'yellow', 'sand')


def clinker(wall='ochre', **more):                                             # Ostheim: pale or orange clinker with red bands and red window arches
    return {**dict(use='old', town=True, wall=wall, trim='sand', side='brick', win=(SEG, WIN), storey=3.3, plinth='grey', dormer='Dormer', bands=True), **more}


KNOWN = {
    'Hackstraße 9': town('sand', base='sand', erker=(.5,), win=(WIN, PED, CAP, CAP, WIN), cover='tiles', dormer='Dormer'),
    'Hackstraße 13-15': town('orange', base='sand', trim='sand', gable=(.2, .8), gablepart='Gable plain', win=(ARCH, WIN, WIN, WIN, ARCH), storey=4.3, pitch=2.6, side='yellow', cover='slate', dormer='Skylight', dormers=10),
    'Hackstraße 17': town('sand', base='sand', erker=(.2,), gable=(.84,), win=(ARCH, SEG, WIN, WIN, WIN)),
    'Hackstraße 19': town('sand', base='sand', erker=(.8,), gable=(.16,), win=(ARCH, SEG, WIN, WIN, WIN), cover='orange'),
    'Hackstraße 21': town('ochre', base='sand', erker=(.3,), win=(WIN, CAP, CAP, WIN), cover='orange', shop=True, dormer='Dormer'),
    'Hackstraße 34': town('white', base='sand', trim='sand', erker=(.25,), gable=(.25, .75), gablepart='Gable plain', win=(ARCH, WIN), cover='tiles', dormer='Dormer', side='white'),
    'Hackstraße 32': town('cream', base='light', trim='light', gable=(.5,), gablepart='Gable plain', win=(WIN, WIN), side='cream'),
    'Heinrich-Baumann-Straße 37': town('ochre', base='light', trim='light', win=(ARCH, SHUT), cover='brown', side='ochre', dormer='Dormer', storey=3.6),
    'Heinrich-Baumann-Straße 42': town('sand', base='sand', erker=(.3, .7), win=(WIN, WIN), cover='brown', dormer='Dormer'),
    'Stöckachstraße 1': town('ochre', base='sand', trim='sand', erker=(.15, .6), erkerwall='ochre', win=(WIN, WIN), side='ochre', cover='brown', dormer='Dormer'),
    'Hackstraße 1b': home('white', trim='white', base='dark', storey=3.1, balcony=False), 'Hackstraße 2': office('white', band='dark', trim='concrete', shop=True),
    'Hackstraße 12': office('white', band='concrete', trim='white', storey=3.1), 'Hackstraße 60': office('white', band='concrete', trim='white', storey=3.2),
    'Schwarenbergstraße 34': dict(use='works', wall='concrete', trim='white', storey=5.2),
    'Ostendstraße 20': town('white', base='white', trim='light', erker=(.25,), erkerwall='white', win=(ARCH, ARCH, WIN, WIN), side='white', cover='brown', shop=False),
    'Ostendstraße 35': home('cream', town=True, trim='sand', win=SHUT, balcony=False, storey=3.1), 'Rotenbergstraße 83': home('cream', town=True, trim='sand', win=SHUT, balcony=False, storey=3.1),
    'Ostendstraße 37': town('ochre', base='sand', trim='sand', erker=(.12,), erkerwall='ochre', win=(ARCH, WIN, SEG, WIN), cover='brown', dormer='Skylight', side='ochre', storey=3.9),
    'Ostendstraße 39': town('yellow', base='sand', trim='brick', win=(ARCH, WIN, SEG, WIN), cover='brown', dormer='Dormer', side='yellow', storey=3.7),
    'Teckstraße 36': town('ochre', base='sand', trim='brick', win=(ARCH, WIN), cover='brown', side='ochre'),
    'Ostendstraße 42': plain('cream', shop=True), 'Ostendstraße 44': clinker('ochre', top='white'),
    'Ostendstraße 43': clinker('ochre', shop=True, cover='orange', dormer='Skylight'), 'Ostendstraße 45': clinker('ochre', cover='brown', dormer='Skylight'),
    'Ostendstraße 46': clinker('light', cover='tiles'), 'Ostendstraße 48': clinker('light', cover='tiles'), 'Ostendstraße 47': clinker('sand'), 'Ostendstraße 49': clinker('sand'),
    'Ostendstraße 50': clinker('orange', cover='brown'), 'Ostendstraße 52': clinker('orange', shop=True, cover='brown'), 'Ostendstraße 54': clinker('orange', cover='brown'),
    'Ostendstraße 51': clinker('ochre', shop=True, cover='brown'), 'Ostendstraße 53': clinker('ochre', cover='brown'), 'Ostendstraße 55': clinker('brick', trim='light', cover='tiles'),
    'Ostendstraße 57': clinker('brick', trim='light', shop=True, cover='tiles'), 'Ostendstraße 56': clinker('orange', dormers=1, cover='brown'), 'Ostendstraße 58': clinker('orange', dormers=1, cover='brown'),
    'Ostendstraße 59': clinker('light', base='sand', gable=(.5,), gablepart='Gable plain', shop=True, cover='brown', storey=3.7),
    'Ostendstraße 60': clinker('ochre', base='brown', trim='brown', erker=(.5,), erkerwall='brown', shop=True, cover='brown', storey=3.7),
    'Ostendstraße 61': town('ochre', base='sand', win=(WIN, SEG, WIN), shop=True, side='brick', cover='brown', dormer='Dormer'),
    'Rotenbergstraße 94': clinker('brick'),
    'Landhausstraße 188': office('white', band='concrete', trim='white', storey=3.0),
    'Landhausstraße 255': dict(use='old', wall='brick', base='sand', trim='sand', win=(ARCH, SEG, WIN), storey=4.6, pitch=2.5, courses=True, plinth='sand', cover='slate'),
    'Theurerstraße 2': office('white', band='concrete', trim='concrete', storey=3.7),
}
for road, numbers, colour in (('Ostend', (21, 23, 25, 27, 29), 'white'), ('Landhaus', (209, 213, 215, 219, 221, 223), 'cream'), ('Landhaus', (230, 232, 234, 236, 238), 'light'),
                              ('Rotenberg', (77, 79, '81a', '81b'), 'white'), ('Hack', (33, 37, 39), 'cream')):      # long uniform rows
    for n in numbers:
        KNOWN[f'{road}straße {n}'] = plain(colour)
GABLES = {                                                                     # curved gables the survey leaves out: wall, metres along it, foot, width
    310628489: [((-49.35, 45.69), (-48.84, 41.87), 1.95, 7.9, .95)],
    99917941: [((228.36, -17.52), (218.27, -16.92), 7.6, 13.3, 1), ((214.15, -19.6), (209.2, -32.92), 3, 12.9, 1)],
}
OTHERS = {                                                                     # OSM ways
    122557758: dict(use='old', wall='brick', base='sand', trim='sand', win=(ARCH, WIN, SEG, WIN), storey=4.2, pitch=3.0, courses=True, plinth='sand', dormer='Dormer'),     # Karl-Olga-Krankenhaus of 1894
    122557756: office('white', band='concrete', trim='white', storey=3.6), 122557779: office('concrete', band='dark', trim='white', storey=3.7),                       # its new wing; modern block behind Hackstraße
    1336146082: dict(office('white', band=None, trim='white', storey=4.0), nodoor=True),                                                                                              # entrance hall; height estimated
}


def specs(h):
    faces = [r for p in h['parts'] for r in p['roofs']]
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    spec = OTHERS.get(h['id']) or KNOWN.get(h['address'])
    k, seed = pick(h['id'] % 7919), h['id'] % 613
    tall = (top - (0 if level else 3.5)) / h['levels'] if h['levels'] else 9
    if not spec and h['use'] in ('apartments', 'yes', 'house', 'residential') and not level and top > 11.5 and area < 420 and tall > 3.2 and pick(seed, 1) < .75:
        wall = STONES[int(k * 12)]
        if top < 19.8 and wall in ('ochre', 'orange', 'brick', 'light', 'sand') and h['address'].startswith(('Landhaus', 'Haußmann')):
            spec = clinker(wall, trim='light' if wall == 'brick' else 'sand', gable=(.5,) if pick(seed, 7) < .15 else (), **(dict(base='sand') if pick(seed, 4) < .4 else {}))
        else:
            bays = pick(seed, 6)
            spec = town(wall, trim='light' if wall in ('light', 'cream') else 'sand', base='sand' if k * 40 % 1 < .7 else 'plinth', win=ROWS[int(k * 50) % 5],
                        side='brick' if k * 70 % 1 < .5 else 'ochre', erkerwall='sand', erker=(.5,) if bays < .18 else (.25,) if bays < .3 else (),
                        gable=(.5,) if pick(seed, 7) < .15 else ())
    elif not spec:
        spec = dict(filder_houses.specs(h), town=True)
    return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec


def ornament(h, record, track):
    "curved gables, the red courses of the clinker houses, kept clear of the windows, and the rendered top floor of Ostendstraße 44"
    for a, b, u, z, width in GABLES.get(h['id'], ()):
        put('Gable', Wall(record['g'], a, b), u, z, 'light', .1, width)
    spec = specs(h)
    if not spec.get('bands'):
        return
    ring = record['ring']
    for part in h['parts']:
        for q in part['walls']:
            foot = [p for p in q if p[2] < .01]
            if len(foot) != 2:
                continue
            w = Wall(record['g'], foot[0][:2], foot[1][:2])
            if not faces_track(ring, w.n, track):
                w = Wall(record['g'], foot[1][:2], foot[0][:2])
            if w.L < 1.5 or not faces_track(ring, w.n, track):
                continue
            eave = min(p[2] for p in q if p[2] > 1)
            floors = max(1, round((eave - PLINTH - .1) / spec['storey']))
            step = (eave - PLINTH) / floors
            red = stone('red' if spec['wall'] in ('brick', 'orange') else 'brick')
            for f in range(floors):
                z = PLINTH + f * step
                if f and not (spec.get('top') and f == floors - 1):
                    w.face(red, 0, w.L, z - .2, z - .06, .03)
                    w.face(red, 0, w.L, z + .02, z + .09, .03)
                    w.face(red, 0, w.L, z + .5, z + .64, .03)
                elif not f and not spec['shop'] and not spec.get('base'):
                    w.face(red, 0, w.L, z + .5, z + .64, .03)
            w.face(red, 0, w.L, eave - .42, eave - .2, .03)
            if spec.get('top'):
                w.face(stone(spec['top']), 0, w.L, PLINTH + (floors - 1) * step, eave, .012)


def build(name, title, cameras):
    track = json.loads((ROOT / 'tools/street-houses.json').read_text())[name]['track']
    street(name, title, specs, lambda h, record: ornament(h, record, track), cameras, SURVEY)
