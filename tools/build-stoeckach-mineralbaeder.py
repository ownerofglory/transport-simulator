"""Build the houses along Neckarstraße from Stöckach to Mineralbäder; façades follow photographs, outlines OpenStreetMap."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import Wall, beam, flat, pick, turning
from street_houses import number, put, roofing, stone, street

CAP, PED, SEG, WIN, ARCH = 'Window cap', 'Window pediment', 'Window segment', 'Window', 'Window arch'


def old(floors, wall, **more):
    return dict(kind='old', floors=floors, wall=wall, **more)


def plain(floors, wall, **more):
    return dict(kind='plain', floors=floors, wall=wall, **more)


def office(floors, wall, **more):
    return dict(kind='office', floors=floors, wall=wall, roof='flat', **more)


NECKAR = {
    '148': old(5, 'yellow', base='pink', trim='yellow', roof='mansard', tiles='tiles', arch=True, erker=(.22, .72), gable=(.72,), gablepart='Gable plain', quoins=False),
    '149': old(3, 'grey', trim='light', roof='steep', tiles='tiles', storey=4.4, arch=True, win=(ARCH, WIN, WIN), gable=(.2, .8), gablepart='Gable plain', dormers=6),
    '150': old(5, 'sand', trim='light', roof='mansard', shop=True, win=(WIN, CAP, SEG, WIN)),
    '152': old(5, 'brown', trim='sand', roof='mansard', shop=True, win=(WIN, PED, CAP, WIN), erker=(.5,)),
    '154': old(5, 'sand', trim='sand', roof='mansard', shop=True, win=(WIN, CAP, CAP, WIN)),
    '156': old(5, 'ochre', trim='light', roof='mansard', shop=True, tiles='tiles', win=(WIN, SEG, CAP, WIN)),
    '158A': old(5, 'sand', base='brown', trim='light', roof='steep', tiles='slate', shop=True, street=True, tower=45, hat='cone', radius=1.6, rise=1.4),
    '158B': old(5, 'light', base='brown', trim='light', roof='mansard', street=True),
    '160': old(5, 'ochre', base='brown', trim='sand', roof='steep', tiles='slate', shop=True, gable=(.3,), win=(WIN, CAP, CAP, WIN)),
    '162': old(5, 'sand', base='brown', trim='light', roof='mansard', shop=True),
    '164': old(4, 'red', base='plinth', trim='sand', roof='low', arch=True, win=(ARCH, WIN, WIN, WIN)),
    '168A': old(5, 'blue', base='light', trim='light', roof='mansard', tiles='tiles', arch=True, erker=(.25, .75), quoins=False, win=(ARCH, WIN, WIN, ARCH, WIN), tower=225,
                hat='cap', radius=1.6, rise=.6),
    '168B': old(5, 'lilac', base='light', trim='light', roof='mansard', tiles='tiles', arch=True, erker=(.25, .75), quoins=False, win=(ARCH, WIN, WIN, ARCH, WIN)),
    '170': plain(5, 'red', roof='hip', tiles='tiles', trim='white', shop=True),
    '172': plain(5, 'cream', base='concrete', roof='mansard', tiles='copper', dormer='Skylight', trim='cream'),
    '178': old(5, 'light', trim='cream', roof='mansard', tiles='tiles', shop=True, erker=(.5,), quoins=False),
    '180': plain(6, 'cream', roof='mansard', tiles='slate', shop=True), '182': office(4, 'cream'),
    '188': plain(6, 'pink', band='red', roof='flat', shop=True), '190': plain(6, 'pink', band='red', roof='flat', shop=True),
    '192': plain(5, 'yellow', roof='mansard', tiles='slate', erker=(.25,)), '194': plain(5, 'white', band='brown', roof='flat', shop=True),
    '196': old(5, 'light', trim='cream', roof='mansard', tiles='brown', erker=(.3,), shop=True, quoins=False),
    '198': old(5, 'light', trim='cream', roof='mansard', tiles='brown', erker=(.4,), shop=True, street=True, tower=320, hat='cap', radius=2.0, rise=.9, win=(WIN, CAP, SEG, WIN)),
    '200': plain(5, 'white', roof='hip', tiles='brown'), '208': plain(5, 'lilac', roof='mansard', tiles='brown', dormers=5),
    '212': plain(5, 'cream', roof='mansard', tiles='brown'),
    '214': old(4, 'light', base='light', trim='cream', roof='steep', tiles='slate', arch=True, street=True, gable=(.75,), gablepart='Gable plain', tower=320, hat='dome', radius=2.9,
               rise=1.0, quoins=False, win=(ARCH, WIN, WIN, WIN)),
    '216': dict(kind='plain', floors=5, wall='white', roof='flat', shop=True, erker=(.7,), erkerwall='dark'),
    '218': plain(5, 'cream', roof='low', tiles='brown', shop=True, parapet='yellow', balcony=tuple((.72, f, 'solid') for f in (1, 2, 3, 4))),
    '220': plain(5, 'lilac', roof='low', tiles='brown'), '222': plain(5, 'lilac', roof='low', tiles='brown'), '224': plain(5, 'cream', roof='low', tiles='brown'),
    '226': plain(5, 'cream', roof='low', tiles='brown', shop=True),
    '240': plain(5, 'white', roof='flat', shop=True), '242': old(5, 'orange', base='brown', trim='light', roof='low', tiles='tiles', quoins=False, win=(WIN, WIN, WIN, WIN)),
    '244': old(5, 'orange', base='brown', trim='light', roof='low', tiles='tiles', quoins=False, win=(WIN, WIN, WIN, WIN)),
    '246': old(4, 'ochre', base='ochre', trim='yellow', roof='steep', tiles='brown', gable=(.3, .72), gablepart='Gable plain', street=True, erker=(.72,)),
    '145': office(6, 'white', trim='white'), '155': dict(kind='office', floors=4, wall='cream', roof='hip', tiles='tiles', dormers=0),
    '189': office(4, 'white', trim='white'), '193': plain(5, 'cream', roof='hip', tiles='brown'),
    '195': plain(4, 'white', win=('Window box',), base='concrete', roof='flat', storey=3.2), '207': office(5, 'cream'),
    '209': plain(5, 'cream', base='tile', roof='low', tiles='brown'), '211': plain(5, 'white', roof='low', tiles='brown', shop=True),
    '213': plain(5, 'white', roof='low', tiles='brown'), '215A': old(4, 'ochre', trim='light', roof='low'), '215B': old(4, 'ochre', trim='light', roof='low'),
    '217': old(4, 'sand', trim='light', roof='mansard'), '221': office(4, 'white', trim='white'), '227': office(4, 'cream'), '229': plain(5, 'cream', roof='low', tiles='brown'),
    '231': plain(5, 'yellow', base='orange', roof='low', tiles='brown', street=True, parapet='white', balcony=tuple((.8, f, 'solid') for f in (1, 2, 3, 4))),
    '233': old(5, 'light', trim='cream', roof='mansard', erker=(.25, .75), quoins=False),
    '237': plain(2, 'cream', roof='hip', tiles='brown'), '239': dict(kind='plain', floors=2, wall='orange', base='pink', roof='gable', tiles='brown', trim='light'),
    '241': dict(kind='plain', floors=2, wall='orange', base='pink', roof='gable', tiles='brown', trim='light'),
}
TOWERS = {25744609: 14, 25744610: 15}                                           # broadcasting house: OSM way and floors
TERRACES, ENTRANCE = 137027207, 921047906


def specs(h):
    if h['id'] == TERRACES:
        return dict(kind='low', floors=1, bays=1, wall='concrete', roof='flat', blank=True, trim='concrete', plinth='concrete', storey=3.4)
    if h['id'] == ENTRANCE:
        return office(3, 'concrete', trim='concrete')
    if h['id'] in TOWERS:
        return office(TOWERS[h['id']], 'dark', trim='concrete', all=True)
    if h['id'] == 438666583:
        return office(4, 'white', trim='white')
    if h['id'] == 121252955:                                                   # white block with loggias
        return plain(6, 'white', roof='mansard', tiles='brown', dormer='Skylight', balcony=tuple((x, f, 'solid') for x in (.22, .78) for f in (1, 2, 3, 4, 5)))
    n = number(h['address'].replace('200-202', '200'), 'Neckarstraße')
    if n in NECKAR:
        return NECKAR[n]
    if h['address'] == 'Kuhnstraße 2':
        return office(5, 'cream')
    if h['address'] == 'Rieckestraße 13':
        return old(4, 'brick', trim='brick', plinth='concrete', roof='low', gable=(.17, .83), gablepart='Gable plain', pairs='all', dormers=0)
    if h['address'].startswith('House'):
        return plain(5 if h['distance'] < 16 else 2, 'cream', roof='low', tiles='brown')
    k = pick(h['id'] % 997)                                                    # side streets: quiet variants of the neighbours
    return old(4, ('sand', 'light', 'ochre', 'brick')[int(k * 8)], trim='light', roof='mansard') if k < .5 else \
        plain(h['levels'] or 4, ('cream', 'white', 'yellow', 'lilac')[h['id'] % 4], roof='hip', tiles=('tiles', 'brown')[h['id'] % 2])


def special(h, r):
    g, top = r['g'], r['top']
    if h['id'] in TOWERS:                                                     # white service deck, sun-shade rails and aerials
        ring = r['ring']
        for a, b in zip(ring, ring[1:] + ring[:1]):
            w = Wall(g, a, b)
            for f in range(TOWERS[h['id']]):
                z = .25 + 3.7 + 3.35 * f
                if z < top:
                    w.box(stone('concrete'), 0, w.L, z - .1, z + .04, .5, .95)
            w.face(stone('blue'), 0, w.L, top - .1, top + 1.5, .3)
            for u in (.1, w.L / 2, w.L - .1):
                w.box(stone('white'), u - .06, u + .06, 3, top, .8, .92)
        c = r['centre']
        beam(g, stone('concrete'), (c.x, c.y, top), (c.x, c.y, top + 4), 9, 7)
        for k in range(3):
            beam(g, stone('white'), (c.x - 3 + 3 * k, c.y, top + 4), (c.x - 3 + 3 * k, c.y, top + 9 - k), .18)
    elif number(h['address'], 'Neckarstraße') == '149':                         # ridge turret of the grammar school
        c = r['centre']
        turning(g, stone('light'), c.x, c.y, [(1.5, top + 4), (1.5, top + 8)], 8, False)
        turning(g, roofing('copper'), c.x, c.y, [(1.8, top + 8), (1.5, top + 9.2), (.6, top + 10), (0, top + 13)], 8, False)


street('stoeckach-mineralbaeder', 'Stöckach to Mineralbäder', specs, special, [
    ('1 Stoeckach', (-385, -345, 8), (-300, -262, 10), 24), ('2 South-west half', (-250, -222, 8), (-160, -146, 10), 24), ('3 Metzstrasse', (-100, -90, 8), (0, -14, 10), 24),
    ('4 Broadcasting house', (60, 60, 10), (165, 125, 22), 24), ('5 From above', (150, -350, 300), (-20, 0, 0), 30), ('6 Villastrasse', (215, 190, 8), (310, 285, 10), 24)])
