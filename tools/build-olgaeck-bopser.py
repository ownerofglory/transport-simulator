"""Build the houses along the Stadtbahn from Olgaeck to Bopser; façades follow photographs, outlines OpenStreetMap."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, beam, pick, turning
from street_houses import number, roofing, stone, street

CAP, PED, SEG, WIN, ARCH = 'Window cap', 'Window pediment', 'Window segment', 'Window', 'Window arch'


def old(floors, wall, **more):
    return dict(kind='old', floors=floors, wall=wall, **more)


def plain(floors, wall, **more):
    return dict(kind='plain', floors=floors, wall=wall, **more)


HOHENHEIMER = {
    '5': old(4, 'orange', base='sand', trim='sand', roof='low', bays=6, win=(WIN, PED, CAP, WIN)),
    '7': old(4, 'yellow', base='sand', trim='sand', roof='low', win=(WIN, CAP, SEG, WIN)),
    '9': old(4, 'orange', base='sand', trim='sand', roof='low', win=(WIN, CAP, CAP, WIN)),
    '12': old(3, 'brown', base='brown', trim='sand', roof='low', storey=4.5, win=(WIN, ARCH, WIN), dormers=0, tiles='copper', street=True),
    '21': dict(kind='office', floors=7, wall='white', roof='flat', trim='white'),
    '25': old(4, 'cream', base='white', trim='light', tower=330, hat='cap', radius=2.4, rise=.3, shop=True, win=(WIN, SEG, CAP, WIN), street=True),
    '27': old(4, 'grey', trim='grey', shop=True, win=(WIN, CAP, CAP, WIN)),
    '29': old(4, 'sand', trim='sand', shop=True, win=(WIN, PED, CAP, WIN)),
    '30': plain(5, 'cream', roof='flat'),
    '32': plain(4, 'white', roof='hip', tiles='tiles'),
    '34': plain(4, 'white', roof='hip', tiles='tiles'),
    '31': old(4, 'grey', trim='sand', win=(WIN, CAP, WIN, WIN)),
    '33': old(5, 'sand', base='brown', trim='light', roof='low', win=(WIN, PED, CAP, CAP, WIN), balcony=((.83, 1, 'stone'),)),
    '35': old(5, 'sand', base='brown', trim='light', roof='low', win=(WIN, PED, CAP, CAP, WIN), balcony=((.2, 2, 'stone'),)),
    '36': old(4, 'sand', base='brown', trim='light', roof='low', win=(WIN, CAP, PED, WIN), pairs=1, balcony=((.5, 1, 'stone'),)),
    '37': plain(6, 'white', roof='flat'),
    '38': old(5, 'sand', base='brown', trim='light', roof='low', shop=True, win=(WIN, CAP, SEG, CAP, WIN), street=True, dormers=1, dormer='Dormer'),
    '39': plain(6, 'cream', roof='hip', tiles='brown'),
    '40': old(5, 'sand', base='brown', trim='light', roof='low', win=(WIN, CAP, PED, CAP, WIN)),
    '41A': old(5, 'light', trim='light', arch=True, tiles='tiles', erker=(.2, .8), tower=60, hat='cone', radius=1.3, rise=2.6, win=(ARCH, WIN, CAP, WIN, ARCH),
               balcony=((.5, 1, 'stone'),)),
    '41C': plain(6, 'white', roof='flat'),
    '42': old(4, 'grey', base='brown', trim='sand', roof='low', pairs='all', win=(WIN, SEG, CAP, WIN)),
    '43': plain(6, 'cream', roof='hip', tiles='brown'),
    '44': old(5, 'sand', base='brown', trim='sand', roof='low', pairs=1, win=(WIN, WIN, CAP, SEG, WIN)),
    '45': plain(6, 'white', roof='hip', tiles='brown', shop=True),
    '46': old(5, 'brown', trim='sand', roof='low', win=(WIN, PED, CAP, CAP, WIN)),
    '47': old(5, 'light', trim='light', arch=True, roof='steep', tiles='tiles', tower=135, hat='dome', radius=1.7, rise=1.6, street=True, gable=(.3,),
              gablepart='Gable plain', balcony=((.72, 2, 'stone'), (.72, 3, 'stone')), win=(ARCH, WIN, WIN, WIN)),
    '48': old(5, 'sand', base='brown', trim='light', roof='low', win=(WIN, SEG, CAP, CAP, WIN)),
    '50A': old(5, 'red', base='brown', trim='brown', roof='low', win=(WIN, CAP, PED, CAP, WIN)),
    '50B': old(5, 'red', base='brown', trim='brown', roof='low', win=(WIN, CAP, SEG, CAP, WIN)),
    '52': old(5, 'red', base='brown', trim='brown', roof='low', tower=170, hat='cap', radius=1.6, rise=.2, shop=True, street=True, win=(WIN, CAP, SEG, CAP, WIN)),
    '53': plain(6, 'cream', base='grey', shop=True, roof='mansard', tiles='brown', street=True),
    '54': old(5, 'yellow', trim='cream', roof='hip', erker=(.8,), arch=True, win=(ARCH, SEG, CAP, WIN, WIN), balcony=((.17, 1, 'stone'),)),
    '55': old(4, 'red', base='sand', trim='sand', roof='low', pairs=0, win=(WIN, CAP, CAP, WIN), quoins=True),
    '56': old(4, 'orange', base='light', trim='light', roof='mansard', arch=True, pairs=1, win=(ARCH, PED, CAP, WIN), dormer='Skylight'),
    '58A': old(4, 'ochre', base='sand', trim='yellow', roof='low', pairs=0, win=(WIN, PED, SEG, WIN)),
    '58B': old(4, 'ochre', base='sand', trim='yellow', roof='low', pairs=1, win=(WIN, PED, SEG, WIN)),
    '59': old(4, 'light', base='light', trim='cream', roof='low', win=(WIN, CAP, SEG, WIN), balcony=((.5, 1, 'stone'),)),
    '60A': old(5, 'cream', base='sand', trim='light', roof='low', win=(WIN, WIN, CAP, WIN, WIN)),
    '60B': old(5, 'cream', base='sand', trim='light', roof='low', win=(WIN, WIN, CAP, WIN, WIN)),
    '61': old(4, 'ochre', trim='sand', roof='mansard', win=(WIN, SEG, CAP, WIN), dormers=3),
    '62': old(5, 'cream', base='sand', trim='light', roof='low', win=(WIN, CAP, CAP, WIN, WIN)),
    '63': old(4, 'light', base='light', trim='cream', plinth='plinth', roof='low', win=(WIN, CAP, SEG, WIN), balcony=((.5, 1, 'stone'),)),
    '64': old(4, 'ochre', base='sand', trim='sand', roof='low', shop=True, street=True, win=(WIN, CAP, PED, WIN)),
    '65': old(4, 'light', base='pink', trim='light', roof='low', win=(WIN, SEG, CAP, WIN)),
    '66': old(4, 'ochre', base='sand', trim='sand', roof='low', pairs=0, win=(WIN, CAP, CAP, WIN)),
    '67': old(5, 'light', trim='cream', roof='steep', tiles='slate', erker=(.55,), erkertop=2.4, quoins=False),
    '68': old(4, 'grey', base='grey', trim='light', roof='low', win=(WIN, PED, SEG, WIN)),
    '69': old(5, 'sand', base='sand', trim='light', roof='mansard', erker=(.16, .84), quoins=False),
    '70A': plain(5, 'cream', roof='hip', tiles='brown', balcony=((.25, 1, 'solid'), (.25, 2, 'solid'), (.25, 3, 'solid'))),
    '71A': old(4, 'grey', trim='sand', roof='mansard', erker=(.25, .8), win=(WIN, SEG, CAP, ARCH)),
    '71B': old(4, 'grey', trim='sand', roof='mansard', erker=(.2, .75), win=(WIN, SEG, CAP, ARCH)),
    '72': plain(5, 'red', roof='hip', tiles='tiles', trim='white', balcony=tuple((x, f, 'iron') for x in (.2, .8) for f in (1, 2, 3, 4)), dormers=3, dormer='Dormer'),
    '73': old(4, 'brown', trim='sand', roof='low', win=(WIN, CAP, PED, WIN)),
    '74': plain(5, 'pink', roof='hip', tiles='tiles', trim='white', balcony=tuple((x, f, 'iron') for x in (.25, .75) for f in (1, 2, 3)), dormers=2, dormer='Dormer'),
    '75': plain(6, 'pink', roof='hip', tiles='brown', parapet='pink', balcony=tuple((x, f, 'solid') for x in (.12, .31, .5, .69, .88) for f in (1, 2, 3, 4, 5))),
    '76': old(4, 'sand', trim='light', roof='mansard', win=(WIN, CAP, CAP, WIN)),
    '81': old(4, 'sand', base='sand', trim='light', roof='mansard', arch=True, win=(ARCH, WIN, CAP, WIN), dormer='Skylight', balcony=((.5, 1, 'stone'),)),
    '83': old(4, 'sand', base='sand', trim='light', roof='mansard', arch=True, win=(ARCH, WIN, CAP, WIN), dormer='Skylight'),
    '85': old(4, 'red', base='brown', trim='sand', roof='mansard', arch=True, gable=(.35,), erker=(.35,), win=(ARCH, CAP, CAP, ARCH)),
    '87': old(4, 'red', base='brown', trim='sand', roof='mansard', arch=True, gable=(.62,), erker=(.62,), win=(ARCH, CAP, CAP, ARCH)),
    '91': dict(kind='glass', floors=5, wall='green', base='brown', roof='flat', trim='green', street=True),
}
OTHERS = {
    'Charlottenstraße 20': plain(5, 'cream', shop=True), 'Charlottenstraße 21': plain(6, 'white', shop=True), 'Charlottenstraße 21C': plain(5, 'cream', shop=True),
    'Charlottenstraße 22': plain(5, 'yellow', shop=True, tiles='tiles'), 'Charlottenstraße 23': plain(5, 'mint', shop=True),
    'Charlottenstraße 24': old(5, 'sand', shop=True, roof='mansard'), 'Charlottenstraße 25': old(4, 'grey', shop=True, roof='low'),
    'Charlottenstraße 26': plain(5, 'cream', shop=True), 'Charlottenstraße 27': plain(5, 'white', shop=True),
    'Charlottenstraße 29': dict(kind='office', floors=6, wall='cream', roof='flat', shop=True, street=True),
    'Charlottenstraße 31': dict(kind='office', floors=6, wall='cream', roof='flat', shop=True, street=True),
    'Charlottenstraße 38': plain(3, 'cream', shop=True, roof='flat'), 'Charlottenstraße 40': plain(5, 'white', shop=True, roof='hip', street=True),
    'Charlottenstraße 42': plain(2, 'cream', shop=True, roof='flat'), 'Charlottenstraße 44': dict(kind='office', floors=6, wall='white', roof='flat', shop=True),
    'Dobelstraße 2': old(5, 'orange', base='sand', trim='yellow', roof='mansard', tower=250, hat='cap', radius=1.7, rise=.4, street=True, gable=(.6,), win=(WIN, SEG, CAP, WIN)),
    'Dobelstraße 4': old(4, 'red', base='brown', trim='sand', roof='steep', tiles='slate', win=(WIN, CAP, WIN, WIN)),
    'Dobelstraße 3': old(4, 'cream', trim='light', roof='mansard'),
    'Alexanderstraße 42': plain(6, 'cream', roof='flat'), 'Nagelstraße 2': old(4, 'sand', trim='light', roof='mansard'),
    'Atos Klinik': None,
}


def specs(h):
    n = number(h['address'], 'Hohenheimer Straße')
    if n in HOHENHEIMER:
        return HOHENHEIMER[n]
    if h['address'] in OTHERS:
        return OTHERS[h['address']]
    if h['address'].startswith('Hohenheimer Straße') and h['distance'] > 24 or not h['address'] or h['address'].startswith(('House', 'Sporthalle')):
        return dict(kind='low', floors=max(1, min(h['levels'] or 2, 3)), wall='cream', roof='flat', nodoor=True)
    k = pick(h['id'] % 997)                                                    # side streets: quiet variants of the neighbours
    return old(4, ('sand', 'light', 'ochre', 'grey', 'orange')[int(k * 5)], trim='light', roof=('low', 'mansard')[h['id'] % 2]) if k < .75 else plain(4, 'cream', tiles='tiles')


def special(h, r):
    if number(h['address'], 'Hohenheimer Straße') != '12':
        return
    g, top = r['g'], r['top']                                                  # domed corner pavilion of the former building trades school
    c = max(r['ring'], key=lambda p: p.y)
    c = c + (r['centre'] - c).normalized() * 8.5
    turning(g, stone('brown'), c.x, c.y, [(6.2, top - .5), (6.2, top + 3.6)], 8, False)
    turning(g, stone('sand'), c.x, c.y, [(6.2, top + 3.2), (6.9, top + 3.6), (6.9, top + 3.95), (6.1, top + 4)], 8, False)
    turning(g, roofing('copper'), c.x, c.y, [(6.2, top + 3.95), (6.0, top + 6), (5.2, top + 8.2), (3.8, top + 9.9), (2.2, top + 10.7), (1.7, top + 10.9), (1.7, top + 12.6),
                                             (2.1, top + 12.8), (1.2, top + 13.9), (.25, top + 14.6), (0, top + 14.7)], 16)
    beam(g, stone('dark'), (c.x, c.y, top + 14.5), (c.x, c.y, top + 18), .1)
    for k in range(8):
        a = math.pi * (k + .5) / 4
        d = V((math.cos(a), math.sin(a)))
        s = V((-d.y, d.x))
        for u in (-1.1, 1.1):
            p = c + d * 5.8 + s * u
            beam(g, stone('dark'), (p.x, p.y, top + .5), (p.x, p.y, top + 2.7), .95, .1)


street('olgaeck-bopser', 'Olgaeck to Bopser', specs, special, [
    ('1 School and Olgaeck', (12, 275, 12), (50, 180, 10), 24), ('2 Middle', (50, 150, 8), (48, 40, 10), 24), ('3 Dobelstrasse', (49, 30, 8), (16, -90, 10), 24),
    ('4 Towards Bopser', (0, -108, 8), (-104, -226, 10), 24), ('5 From above', (240, -120, 230), (0, -20, 0), 30), ('6 Bopser', (-90, -212, 7), (-181, -325, 11), 24)])
