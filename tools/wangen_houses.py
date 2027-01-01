"""Looks of the houses beside the U9 and U13 from Im Degen through Wangen to Hedelfingen.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images and shops from OpenStreetMap.
Inselstraße 3 and 5, Ulmer Straße 278 and 280, the terraces on Geislinger Straße and St. Christophorus follow photographs; the paint and
ornament of the others are plausible guesses in the manner of their street.
"""
import math

import filder_houses
from filder_houses import SURVEY, home, office
from heslach_houses import ARCH, CAP, ROWS, SEG, SHUT, WIN, country, plain, town
from landmark_building import Wall, arch, disc, face, pick
from street_houses import put, roofing, stone, street

STONES = ('ochre', 'cream', 'orange', 'light', 'sand', 'cream', 'brick', 'yellow', 'light', 'pink', 'ochre', 'grey')
CLINKER = dict(wall='clinker', base='sand', trim='sand', plinth='sand')            # factory of dark clinker on a sandstone foot


def row(wall='cream', **more):                                                 # estate of the twenties: shutters, steep roof full of dormers
    return plain(wall, **{'win': SHUT, 'storey': 3.1, 'dormer': 'Dormer', 'dormers': 3, **more})


KNOWN = {
    'Inselstraße 3': dict(CLINKER, use='old', win=WIN, storey=3.9), 'Inselstraße 5': office(**dict(CLINKER, band='clinker', storey=3.9)),
    'Ulmer Straße 268': row('light', cover='tiles'), 'Ulmer Straße 270': row('light', cover='tiles'), 'Ulmer Straße 272': row('light', cover='tiles'),
    'Ulmer Straße 274': row('white', cover='tiles'), 'Ulmer Straße 278': row('white', cover='tiles'), 'Ulmer Straße 280': row('white', cover='tiles', dormer='Skylight', verge=.02),
    'Ulmer Straße 264-266': home('white', town=True, trim='white', storey=2.9), 'Ulmer Straße 260-262': home('white', town=True, trim='white', storey=2.9),
    'Ulmer Straße 239': office('white', band='concrete', trim='white', storey=3.0), 'Ulmer Straße 255': office('white', band='dark', trim='concrete'),
    'Ulmer Straße 281': row('cream', shop=True), 'Wasenstraße 34A': home('white', trim='white'), 'Wasenstraße 34B': home('white', trim='white'), 'Wasenstraße 34C': home('white', trim='white'),
    'Hedelfinger Straße 9': dict(use='old', wall='brick', base='sand', trim='sand', win=(ARCH, WIN, WIN), storey=4.0, courses=True, plinth='sand'),       # Wilhelmsschule
    'Hedelfinger Straße 58': office('white', band='concrete', trim='white', storey=3.0), 'Hedelfinger Straße 60': office('white', band='concrete', trim='white', storey=2.8),
    'Hedelfinger Straße 80': office('white', band='dark', trim='concrete', storey=3.7), 'Hedelfinger Straße 137': office('white', band='dark', trim='concrete', storey=3.7),
    'Hedelfinger Straße 93': office('white', band=None, trim='white', storey=3.1),
}
for n in (151, 153, 155, 157):
    KNOWN[f'Hedelfinger Straße {n}'] = row('cream', dormers=2)
for n in (95, 97, 99):
    KNOWN[f'Hedelfinger Straße {n}'] = row('light', dormers=2)
OTHERS = {                                                                     # OSM ways
    116884541: dict(use='church', wall='cream', trim='light', cover='tiles'), 116884544: home('cream', trim='white', balcony=False),                     # St. Christophorus and its parish house
    117462255: dict(CLINKER, use='works', shop=True), 117462351: dict(CLINKER, use='old', win=WIN, storey=4.0, shop=False), 103894262: dict(use='parking', wall='concrete', trim='concrete'),
    723504177: home('white', town=True, trim='white', storey=3.1, balcony=False), 413708225: home('cream', town=True, trim='white', balcony=False),       # new wing of the school
    1422043600: dict(use='works', wall='concrete', trim='concrete'),
}


def specs(h):
    faces = [r for p in h['parts'] for r in p['roofs']]
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    spec = OTHERS.get(h['id']) or KNOWN.get(h['address'])
    k, seed = pick(h['id'] % 7919), h['id'] % 613
    if spec:
        pass
    elif h['address'].startswith(('Geislinger', 'Ebersbacher', 'Ludwig-Blum')):  # long white terraces after the war
        spec = plain('light', storey=2.8)
    elif h['use'] in ('apartments', 'yes', 'house') and not level and 10.5 < top < 21 and area < 420 and pick(seed, 1) < .6:
        wall = STONES[int(k * 12)]
        if top < 13.5:
            spec = country(wall)
        else:
            spec = town(wall, trim='light' if wall in ('light', 'cream', 'grey') else 'sand', base='sand' if k * 40 % 1 < .6 else wall, win=(*ROWS[int(k * 50) % 5][:2], WIN), side='cream',
                        cover=None, erker=(.5,) if pick(seed, 6) < .15 else (), gable=(.5,) if pick(seed, 7) < .12 else ())
    else:
        spec = dict(filder_houses.specs(h), town=True)
    return dict(spec, shop=spec.get('shop', bool(h.get('shop')))) if spec['use'] in ('home', 'old', 'office') else spec


def christophorus(g):
    "Bell tower and the cross on the street gable, which the survey leaves out; heights estimated from photographs."
    wall, trim, dark, copper = stone('cream'), stone('light'), stone('dark'), roofing('slate')
    along, across, c, r = (.7, .714), (-.714, .7), (184.3, 66.3), 2.6
    at = lambda s, t, k=1: (c[0] + (along[0] * s + across[0] * t) * r * k, c[1] + (along[1] * s + across[1] * t) * r * k)
    corners = [at(-1, -1), at(1, -1), at(1, 1), at(-1, 1)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        w = Wall(g, a, b)
        w.face(wall, 0, w.L, .4, 23)
        for z in (11.5, 15.5):
            put('Window arch', w, w.L / 2, z, 'light', .02, .6, .8)
        w.box(trim, -.1, w.L + .1, 22.8, 23.1, -.1, .18)
        w.face(dark, .5, w.L - .5, 23.1, 28, -.9)                              # shadow of the open bell chamber
        for u in (0, w.L - .6):
            w.box(wall, u, u + .6, 23.1, 28, -.6, 0)
        for u in (w.L / 2 - .9, w.L / 2 + .6):
            w.box(wall, u, u + .3, 23.1, 28, -.45, -.1)
        disc(w, trim, w.L / 2, 25.9, 1.05, .04, 20)
        disc(w, dark, w.L / 2, 25.9, .88, .07, 20)
        w.box(wall, -.05, w.L + .05, 28, 28.5, -.6, .08)
        o = [(c[0] + (p[0] - c[0]) * 1.16, c[1] + (p[1] - c[1]) * 1.16, 28.5) for p in (a, b)]
        face(g, copper, *o, (*c, 30.4))
        face(g, trim, *reversed(o), (*c, 28.45))
    w = Wall(g, (195.53, 53.93), (183.3, 65.9))
    u = 9.0
    arch(w, stone('pink'), u, 1.9, 1.6, 10.6, .25)
    w.box(dark, u - .09, u + .09, 5.2, 11.6, .25, .4)
    w.box(dark, u - .95, u + .95, 9.3, 9.48, .25, .4)


def stepped_gable(g, a, b, eave, ridge, steps=6):
    w = Wall(g, a, b)
    step = w.L / 2 / steps
    for i in range(steps):
        rise = lambda k: eave + (ridge - eave) * k / steps
        for u in (i * step, w.L - (i + 1) * step):
            w.box(stone('white'), u, u + step, rise(i) - .4, rise(i + 1) + .55, -.35, .06)
            w.box(stone('light'), u - .04, u + step + .04, rise(i + 1) + .55, rise(i + 1) + .67, -.4, .11)


def details(h, record):
    if h['id'] == 116884541:
        christophorus(record['g'])
    if h['id'] == 316007979:                                                   # Ulmer Straße 280
        stepped_gable(record['g'], (-281.67, 23.8), (-275.4, 30.73), 14.2, 20.6)


def build(name, title, cameras):
    street(name, title, specs, details, cameras, SURVEY)
