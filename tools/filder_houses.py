"""Looks of the houses beside the U8 from Vaihingen to Degerloch.

Walls, eaves and roofs are measured (LoD2 model of the state survey), roof colours come from aerial images. The station buildings
follow photographs; the paint of the other houses is a plausible guess.
"""
from landmark_building import pick
from street_houses import street

SURVEY = '; walls and roofs from LoD2, © LGL, www.lgl-bw.de, dl-de/by-2-0, edited'
PAINT = ('white', 'cream', 'cream', 'white', 'yellow', 'light', 'white', 'pink', 'cream', 'grey', 'white', 'orange')


def home(wall, **more):
    return dict(use='home', wall=wall, **more)


def office(wall, **more):
    return dict(use='office', wall=wall, **more)


SPECIAL = {                                                                    # OSM ways
    25937613: dict(use='old', wall='cream', base='sand', trim='sand', win='Window shutters', ground='Window arch', storey=3.9, portal=True, cover='orange', dormer='Dormer', dormers=3,
                   crossgable=(3.4, 4.6)),
    140293027: dict(use='old', wall='cream', base='sand', trim='sand', win='Window shutters', cover='orange', storey=3.0),
    971300449: dict(use='old', wall='ochre', trim='sand', win='Window', ground='Window arch', eaves='brown', storey=3.6),
    43541698: dict(use='old', wall='cream', trim='sand', win='Window', storey=3.3, portal=True),                    # Filderhof
    38785635: dict(use='church', wall='white', trim='white', cover='slate'), 37416799: dict(use='church', wall='light', trim='concrete'),
    1111533037: office('white', band='dark', trim='white', storey=3.5), 1111533039: office('white', band='dark', trim='white', storey=3.5),
    1111533038: office('white', band='dark', trim='white', storey=3.5),
    1028186930: dict(use='home', wall='white', band='dark', storey=3.2, pitch=2.6, balcony=False, base='dark'),       # hotel
    1079983531: office('concrete', trim='dark', band='dark'), 660264262: office('white', band='concrete'), 660264259: office('white', band='dark'),
    116531946: office('white', band='concrete', storey=3.5),
    42383882: office('brick', trim='concrete', storey=3.6), 42383883: office('brick', trim='concrete', storey=3.4), 176328838: office('dark', trim='white'),
    229002397: dict(use='works', wall='white', trim='concrete', shop=True), 145821903: dict(use='works', wall='concrete', trim='white', shop=True, storey=4.4),
    167875847: home('white', pitch=2.4, balcony=False), 167875848: home('white', pitch=2.4, balcony=False), 167875849: home('white', pitch=2.4, balcony=False),
    95739906: office('concrete', band='dark', trim='white', storey=3.4, shop=True), 95740042: dict(use='parking', wall='concrete', trim='concrete'),
    331624760: dict(use='parking', wall='concrete', trim='concrete'), 331258657: home('cream', storey=3.1, balcony=False),
    967739623: home('cream', shop=True, storey=3.3), 654750527: home('white', shop=True, storey=3.0), 49616495: dict(use='old', wall='cream', trim='light', win='Window', storey=3.0),
}


def specs(h):
    if h['id'] in SPECIAL:
        return SPECIAL[h['id']]
    k, use, faces = pick(h['id'] % 9973), h['use'], [r for p in h['parts'] for r in p['roofs']]
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(h['ring'], h['ring'][1:] + h['ring'][:1]))) / 2
    top = max(p[2] for r in faces for p in r)
    level = all(max(p[2] for p in r) - min(p[2] for p in r) < .3 for r in faces)
    if use in ('industrial', 'warehouse') or use in ('yes', 'service', 'retail') and top < 11 and area > 230:
        return dict(use='works', wall=('concrete', 'white', 'light', 'grey')[int(k * 4)], trim='concrete')
    if use in ('office', 'commercial') or use == 'yes' and level and area > 300:
        return office(('white', 'concrete', 'cream', 'white')[int(k * 4)], band=(None, 'concrete', 'dark', None)[int(k * 40) % 4], trim='concrete')
    wall = PAINT[int(k * 12)]
    if level or top > 15:
        return home(('white', 'white', 'cream', 'light')[int(k * 4)], trim='white', parapet=('white', 'concrete', 'dark')[int(k * 30) % 3], storey=2.9)
    if pick(h['id'] % 577, 2) < .38:                                             # older villas and village houses
        return dict(use='home', wall=wall, trim='white' if wall != 'white' else 'cream', win='Window shutters', plinth='concrete', balcony=False)
    return home(wall, trim='white', balcony=h['levels'] >= 3 or pick(h['id'] % 331, 4) < .3)


def build(name, title, cameras):
    street(name, title, specs, None, cameras, SURVEY)
