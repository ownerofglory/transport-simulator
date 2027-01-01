"""Street houses on their mapped outlines, assembled from one set of shared parts.

A house has a shell of its own (walls, courses, roof). Windows, doors, balconies, dormers and gables are linked copies of
the same few meshes; only the colour of their stone changes. Local part axes: x along the wall, y outwards, z up.
"""
import json
import math
import re

import bpy
from mathutils import Matrix, Vector as V
from mathutils.geometry import tessellate_polygon

from landmark_building import ROOT, Wall, batches, face, finish, flat, mat, pick, start, turning

STONE = {
    'sand': (.47, .385, .25), 'light': (.56, .50, .385), 'grey': (.40, .365, .30), 'brown': (.30, .215, .145), 'ochre': (.55, .41, .22),
    'cream': (.64, .59, .48), 'white': (.72, .715, .69), 'red': (.33, .125, .085), 'brick': (.42, .165, .085), 'orange': (.52, .27, .13),
    'pink': (.60, .43, .37), 'plinth': (.27, .155, .125), 'concrete': (.45, .445, .43), 'dark': (.17, .16, .155), 'mint': (.52, .57, .52),
    'lilac': (.51, .49, .52), 'blue': (.60, .645, .72), 'yellow': (.68, .57, .36), 'tile': (.27, .31, .27), 'green': (.10, .17, .13),
    'purple': (.17, .035, .125), 'rubble': (.37, .285, .175), 'clinker': (.215, .115, .09), 'buff': (.56, .475, .31), 'redbrick': (.47, .20, .10), 'salmon': (.58, .27, .20),
}
ROOFS = {'tiles': (.30, .105, .06), 'brown': (.17, .10, .075), 'slate': (.105, .11, .12), 'copper': (.13, .22, .19), 'gravel': (.33, .325, .31),
         'orange': (.40, .155, .075), 'green': (.15, .185, .075), 'metal': (.36, .39, .41), 'white': (.62, .62, .60),
         'glass': (.075, .105, .125)}
colours, PARTS, placed = {}, {}, []


def stone(name):
    if name not in colours:
        colours[name] = mat('Stone ' + name, STONE[name], .92)
    return colours[name]


def roofing(name):
    if 'roof ' + name not in colours:
        colours['roof ' + name] = mat('Roof ' + name, ROOFS[name], .85)
    return colours['roof ' + name]


# ---- shared parts -----------------------------------------------------------------------------------------------------------------------------------------------
class Part:
    def __init__(self, name):
        self.name, self.vs, self.fs, self.ms = name, [], [], []

    def poly(self, m, *pts):
        n = len(self.vs)
        self.vs += pts
        self.fs.append(tuple(range(n, n + len(pts))))
        self.ms.append(m)

    def front(self, m, x0, x1, z0, z1, y):
        self.poly(m, (x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1))

    def box(self, m, x0, x1, y0, y1, z0, z1):
        "without the back, which touches the wall"
        self.front(m, x0, x1, z0, z1, y1)
        self.poly(m, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        self.poly(m, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0))
        self.poly(m, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))
        self.poly(m, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1))

    def slab(self, m, outline, y0, y1):
        "outline counter-clockwise as seen from the street, in x, z with x to the right"
        self.poly(m, *[(-x, y1, z) for x, z in outline])
        for (a, b), (c, d) in zip(outline, outline[1:] + outline[:1]):
            self.poly(m, (-a, y0, b), (-c, y0, d), (-c, y1, d), (-a, y1, b))
        if y0 < 0:
            self.poly(m, *[(-x, y0, z) for x, z in outline[::-1]])

    def back(self, m, x0, x1, z0, z1, y):
        self.poly(m, (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))


T, GL, SASH, IRON, DOOR, ROLL, SHUT = 'trim', 'glass', 'sash', 'iron', 'door', 'roller', 'shutter'      # slot names


def opening(p, w, h, frame=.16, sill=True):
    p.box(T, -w / 2 - frame, -w / 2, 0, .10, 0, h)
    p.box(T, w / 2, w / 2 + frame, 0, .10, 0, h)
    p.box(T, -w / 2 - frame, w / 2 + frame, 0, .12, h, h + frame)
    if sill:
        p.box(T, -w / 2 - frame - .06, w / 2 + frame + .06, 0, .22, -.14, 0)


def sashes(p, w, h, y=.02):
    p.front(GL, -w / 2, w / 2, 0, h, y)
    for x in (-w / 2 + .035, 0, w / 2 - .035):
        p.front(SASH, x - .035, x + .035, 0, h, y + .025)
    for z in (.04, h * .7, h - .04):
        p.front(SASH, -w / 2, w / 2, z - .04, z + .04, y + .03)


def arc(w, z, rise, n=6):
    return [(w / 2 * math.cos(math.pi * k / n), z + rise * math.sin(math.pi * k / n)) for k in range(n + 1)]


def make_parts():
    def new(name):
        PARTS[name] = p = Part(name)
        return p
    W, H = 1.05, 1.95
    for name in ('Window', 'Window cap', 'Window pediment', 'Window segment'):
        p = new(name)
        opening(p, W, H)
        sashes(p, W, H)
        if name != 'Window':
            p.box(T, -W / 2 - .3, W / 2 + .3, 0, .26, H + .3, H + .42)
            for x in (-1, 1):
                p.box(T, x * (W / 2 + .1) - .08, x * (W / 2 + .1) + .08, 0, .18, H + .02, H + .3)
        if name == 'Window pediment':
            p.slab(T, [(-W / 2 - .3, H + .42), (W / 2 + .3, H + .42), (0, H + .84)], 0, .22)
        if name == 'Window segment':
            p.slab(T, [(-W / 2 - .3, H + .42)] + [(W / 2 + .3, H + .42)] + arc(W + .5, H + .42, .36)[1:-1], 0, .22)
    p = new('Window arch')
    p.slab(T, [(-W / 2 - .2, 0), (W / 2 + .2, 0)] + arc(W + .4, H - .35, W / 2 + .2), 0, .07)
    p.poly(GL, *[(-x, .085, z) for x, z in [(-W / 2, .02), (W / 2, .02)] + arc(W, H - .35, W / 2)])
    for x in (-.03, ):
        p.front(SASH, x, x + .06, 0, H + .1, .105)
    p.front(SASH, -W / 2, W / 2, H - .42, H - .34, .11)
    p.box(T, -W / 2 - .28, W / 2 + .28, 0, .2, -.14, 0)
    p = new('Window plain')                                                    # post-war and rear windows with roller shutters
    p.front(GL, -.7, .7, 0, 1.4, .015)
    for x in (-.66, 0, .66):
        p.front(SASH, x - .04, x + .04, 0, 1.4, .035)
    p.front(SASH, -.7, .7, 0, .08, .04)
    p.front(ROLL, -.7, .7, 1.1, 1.4, .05)
    p.box(T, -.8, .8, 0, .12, -.08, 0)
    p = new('Window shutters')                                                 # suburban houses: a sash window between folded shutters
    p.front(GL, -.55, .55, 0, 1.4, .015)
    for x in (-.51, 0, .51):
        p.front(SASH, x - .04, x + .04, 0, 1.4, .035)
    for z in (.04, .95, 1.36):
        p.front(SASH, -.55, .55, z - .04, z + .04, .04)
    for x in (-.86, .86):
        p.box(SHUT, x - .27, x + .27, 0, .05, -.03, 1.43)
    p.box(T, -.62, .62, 0, .12, -.08, 0)
    p = new('Window box')                                                      # deep steel frame of the police offices
    for a, b, c, d in ((-.75, -.62, 0, 1.5), (.62, .75, 0, 1.5), (-.75, .75, 0, .12), (-.75, .75, 1.38, 1.5)):
        p.box(IRON, a, b, 0, .32, c, d)
    p.front(GL, -.62, .62, .12, 1.38, .03)
    p.front(SASH, -.04, .04, .12, 1.38, .05)
    p = new('Glass bay')                                                       # one bay of a ribbon window
    p.front(GL, -.75, .75, 0, 1.6, .02)
    for x in (-.72, 0):
        p.box(IRON, x - .03, x + .03, 0, .07, 0, 1.6)
    p.box(T, -.75, .75, 0, .1, -.1, 0)
    p = new('Shopfront')
    p.front(GL, -1.2, 1.2, .35, 2.75, .02)
    p.box(IRON, -1.25, 1.25, 0, .1, .2, .36)
    for x in (-1.22, 0, 1.22):
        p.box(IRON, x - .035, x + .035, 0, .08, .3, 2.75)
    p.box(IRON, -1.3, 1.3, 0, .24, 2.75, 3.1)
    p = new('Portal')
    p.slab(T, [(-1.0, 0), (1.0, 0), (1.0, 2.5)] + arc(2.0, 2.5, .85)[1:-1] + [(-1.0, 2.5)], 0, .14)
    p.poly(GL, *[(-x, .155, z) for x, z in [(-.62, 2.25), (.62, 2.25), (.62, 2.45)] + arc(1.24, 2.45, .5)[1:-1] + [(-.62, 2.45)]])
    p.front(DOOR, -.62, .62, .1, 2.2, .155)
    p.front(SASH, -.015, .015, .1, 2.2, .165)
    p.box(T, -.9, .9, 0, .5, -.35, .1)
    p = new('Door')
    p.front(DOOR, -.65, .65, 0, 2.3, .03)
    p.front(GL, -.45, .45, .9, 2.1, .045)
    p.box(T, -.95, .95, 0, .75, 2.45, 2.57)
    p = new('Balcony stone')
    p.box(T, -1.5, 1.5, 0, .95, -.2, 0)
    for x in (-1.1, 1.1):
        p.box(T, x - .13, x + .13, 0, .6, -.75, -.2)
    p.box(T, -1.5, 1.5, .8, .95, .82, .98)
    for x in (-1.42, -.47, .47, 1.42):
        p.box(T, x - .09, x + .09, .78, .95, 0, .85)
    for k in range(12):
        if k % 4 != 3:
            p.box(T, -1.23 + k * .236 - .045, -1.23 + k * .236 + .045, .83, .92, 0, .82)
    for x in (-1.5, 1.36):
        p.box(T, x, x + .14, 0, .8, 0, .95)
    p = new('Balcony iron')
    p.box(T, -1.3, 1.3, 0, .9, -.16, 0)
    p.box(IRON, -1.3, 1.3, .84, .9, .92, .98)
    for k in range(14):
        p.front(IRON, -1.27 + k * .195, -1.24 + k * .195, 0, .94, .87)
    for x in (-1.3, 1.26):
        p.box(IRON, x, x + .04, 0, .87, .92, .98)
        for k in range(3):
            p.box(IRON, x, x + .03, .2 + k * .25, .23 + k * .25, 0, .94)
    p = new('Balcony solid')
    p.box(T, -1.6, 1.6, 0, 1.25, -.18, 0)
    p.box(T, -1.6, 1.6, 1.13, 1.25, 0, .95)
    for x in (-1.6, 1.5):
        p.box(T, x, x + .1, 0, 1.2, 0, .95)
    p = new('Dormer')                                                          # stands on the slope, so it reaches back into the roof
    p.box(T, -.75, .75, -1.6, 0, 0, 1.55)
    p.front(GL, -.5, .5, .2, 1.4, .02)
    p.front(SASH, -.035, .035, .2, 1.4, .04)
    p.poly(IRON, (.9, .12, 1.5), (-.9, .12, 1.5), (0, .12, 2.15))
    p.poly(IRON, (0, .12, 2.15), (-.9, .12, 1.5), (-.9, -2, 1.5), (0, -2, 2.15))
    p.poly(IRON, (.9, .12, 1.5), (0, .12, 2.15), (0, -2, 2.15), (.9, -2, 1.5))
    p = new('Dormer flat')
    p.box(IRON, -.8, .8, -1.4, 0, 0, 1.3)
    p.front(GL, -.7, .7, .1, 1.15, .02)
    p.front(SASH, -.03, .03, .1, 1.15, .035)
    p = new('Skylight')                                                        # lies in the slope of a hip roof
    for m, w, a, b, up in ((IRON, .5, .05, -1.2, .05), (GL, .42, -.03, -1.12, .07)):
        p.poly(m, (w, a, a * -.558 + up), (-w, a, a * -.558 + up), (-w, b, b * -.558 + up), (w, b, b * -.558 + up))
    p = new('Gable')                                                           # curved gable with obelisks
    side = [(1.9, 0), (1.9, .9), (1.45, 1.15), (1.35, 1.9), (.95, 2.15), (.8, 2.8), (.35, 3.0), (0, 3.45)]
    p.slab(T, side + [(-x, z) for x, z in side[-2::-1]], -.35, .12)
    p.poly(GL, *[(-x, .135, z) for x, z in [(-.5, .55), (.5, .55)] + arc(1.0, 1.5, .5)])
    p.front(SASH, -.035, .035, .55, 1.95, .15)
    p.box(T, -2.0, 2.0, -.3, .24, -.12, .08)
    p.box(T, -1.45, 1.45, -.3, .2, 1.95, 2.08)
    for x in (-1.75, 1.75):
        p.box(T, x - .12, x + .12, -.12, .12, .9, 1.7)
    p = new('Gable plain')
    p.slab(T, [(1.8, 0), (1.8, .5), (0, 2.6), (-1.8, .5), (-1.8, 0)], -.35, .1)
    p.front(GL, -.5, .5, .35, 1.55, .12)
    p.front(SASH, -.035, .035, .35, 1.55, .14)
    p = new('Chimney')
    p.box(T, -.45, .45, -.3, .3, 0, 1.7)
    p.box(T, -.52, .52, -.37, .37, 1.7, 1.85)
    p.back(T, -.45, .45, 0, 1.7, -.3)
    p.back(T, -.52, .52, 1.7, 1.85, -.37)
    p = new('Cellar window')
    p.front(DOOR, -.42, .42, 0, .38, .04)
    # Seen from afar: a flat frame with a pane.
    p = new('Far Shutters')
    p.front(GL, -.55, .55, 0, 1.4, .06)
    p.front(SASH, -.05, .05, 0, 1.4, .08)
    for x in (-.86, .86):
        p.front(SHUT, x - .27, x + .27, 0, 1.4, .06)
    for name, (w, h, base) in dict(Window=(W, H, 0), Plain=(1.4, 1.1, 0), Glass=(1.44, 1.6, 0), Shop=(2.4, 2.4, .35)).items():
        p = new('Far ' + name)
        if name == 'Window':
            p.front(T, -w / 2 - .2, w / 2 + .2, -.14, h + .2, .05)
        p.front(GL, -w / 2, w / 2, base, base + h, .08)
        p.front(SASH, -.05, .05, base, base + h, .10)


FAR = {'Window': 'Far Window', 'Window cap': 'Far Window', 'Window pediment': 'Far Window', 'Window segment': 'Far Window', 'Window arch': 'Far Window',
       'Window plain': 'Far Plain', 'Window shutters': 'Far Shutters', 'Window box': 'Far Plain', 'Glass bay': 'Far Glass', 'Shopfront': 'Far Shop'}   # other parts keep their shape or vanish
GONE = ('Balcony iron', 'Cellar window')


def put(part, wall, u, z, trim, o=0, sx=1, sz=1):
    placed.append((wall.g, part, wall.p(u, z, o), math.atan2(-wall.d.y, -wall.d.x), sx, sz, trim))


# ---- outlines ---------------------------------------------------------------------------------------------------------------------------------------------------
def tidy(ring):
    "drop jogs that do not matter from the street"
    r, changed = [V(p) for p in ring], True
    while changed and len(r) > 4:
        changed = False
        for i in range(len(r)):
            a, b, c = r[i - 1], r[i], r[(i + 1) % len(r)]
            off = abs((b - a).cross(c - a)) / max((c - a).length, .01)
            if off < .22 or ((b - a).length < .75 and off < .6):
                r.pop(i)
                changed = True
                break
    return r


def inset(ring, ds):
    "moves every edge inwards by its own distance; None when the outline is too narrow for it"
    out, n = [], len(ring)
    for i in range(n):
        a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n]
        e, f = (b - a).normalized(), (c - b).normalized()
        p, q = b + V((-e.y, e.x)) * ds[i - 1], b + V((-f.y, f.x)) * ds[i]
        k = e.cross(f)
        out.append((p + q) / 2 if abs(k) < .12 else p + e * ((q - p).cross(f) / k))
    for i in range(n):
        if (out[(i + 1) % n] - out[i]).dot(ring[(i + 1) % n] - ring[i]) < 0:
            return None
    return out


def within(p, ring):
    hit = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]):
            hit = not hit
    return hit


def nearest(p, line):
    best = None
    for a, b in zip(line, line[1:]):
        a, b = V(a), V(b)
        q = a + (b - a) * min(max((p - a).dot(b - a) / (b - a).length_squared, 0), 1)
        if best is None or (q - p).length < (best - p).length:
            best = q
    return best


# ---- one house --------------------------------------------------------------------------------------------------------------------------------------------------------
KINDS = {  # storey, ground storey, plinth, window spacing
    'old': (3.45, 3.75, 1.0, 2.75), 'plain': (2.85, 3.1, .45, 3.1), 'office': (3.35, 3.7, .25, 1.55), 'glass': (3.4, 4.2, 1.2, 1.55), 'low': (3.4, 3.8, .3, 3.4),
}


def house(h, everyone, track, spec):
    """kind, floors, wall, base (ground floor), trim, roof form and colour, plus:
    win: window type per floor from the ground up; bays; erker: positions 0..1 of bay windows; gable; dormers; balcony: (position, floor, type);
    shop; tower: compass angle of a corner turret; quoins; street: also treat the side streets as fronts."""
    get = spec.get
    ring = tidy(h['ring'])
    g = h['address'] or f"House {h['id']}"
    kind = get('kind', 'plain')
    storey, ground, plinth, pitch = KINDS[kind]
    storey = get('storey', storey)
    floors = get('floors') or h['levels'] or 4
    top = plinth + ground + storey * (floors - 1)
    wall, base, trim = stone(get('wall', 'cream')), stone(get('base', get('wall', 'cream'))), get('trim', get('wall', 'cream'))
    foot, course = stone(get('plinth', 'plinth' if kind == 'old' else 'concrete')), stone(trim)
    n = len(ring)
    centre = sum(ring, V((0, 0))) / n
    ws = [Wall(g, ring[i], ring[(i + 1) % n]) for i in range(n)]
    close = min((nearest((w.a + w.a + w.d * w.L) / 2, track) - (w.a + w.d * w.L / 2)).length for w in ws)
    sides = []
    for w in ws:
        mid = w.a + w.d * w.L / 2
        way = nearest(mid, track) - mid
        others = [o for o in everyone if o is not h and any(within(mid + w.n * .7 + w.d * w.L * t, o['ring']) for t in (-.3, 0, .3))]
        gap = [o for o in everyone if o is not h and within(mid + w.n * 3.5, o['ring'])]
        facing = w.n.dot(way.normalized())
        if get('all'):                                                         # free-standing towers, whatever touches their foot
            sides.append('front')
        elif others:
            sides.append('party')
        elif facing > .55 and way.length < close + 9 or get('street') and facing > -.45 and not gap:
            sides.append('front')
        else:
            sides.append('gap' if gap or abs(facing) < .55 else 'rear')
    side_wall = stone(get('side', 'brown' if kind == 'old' and get('wall') not in ('white', 'cream', 'blue') else get('wall', 'cream')))
    for w, s in zip(ws, sides):
        face(g, foot, w.p(0, -20), w.p(w.L, -20), w.p(w.L, plinth), w.p(0, plinth))
        if s == 'front':
            w.face(base, 0, w.L, plinth, plinth + ground)
            w.face(wall, 0, w.L, plinth + ground, top)
            front(w, spec, kind, floors, plinth, ground, storey, top, pitch, base, course, trim)
        else:
            w.face(side_wall if s != 'rear' or kind != 'old' else stone('cream'), 0, w.L, plinth, top)
            if s != 'party' and w.L > 3 and not get('blank'):
                cols = max(1, round(w.L / (5.5 if s == 'gap' else 3.4)))
                for c in range(cols):
                    for f in range(floors):
                        put('Window plain', w, w.L * (c + .5) / cols, plinth + .85 + (f and ground + storey * (f - 1)), 'cream', 0, .85 if s == 'gap' else 1)
        if s == 'front' and kind == 'old':                                     # main cornice in three steps
            for z, o in ((-.42, .16), (-.24, .34), (-.08, .52)):
                w.box(course, -o if o < .3 else 0, w.L, top + z, top + z + .2, -.02, o)
        else:
            w.box(course, 0, w.L, top - .14, top + .02, -.02, .14)
    covering(g, ring, sides, spec, kind, top, centre, wall, ws, side_wall, trim)
    if get('tower') is not None:
        turret(g, ring, get('tower'), spec, floors, plinth, ground, storey, top, wall, course, trim)
    corners = sorted({c for i, side in enumerate(sides) if side == 'front' for c in (i, (i + 1) % n)})
    return dict(ring=ring, top=top, centre=centre, g=g, front=corners or list(range(n)))


def front(w, spec, kind, floors, plinth, ground, storey, top, pitch, base, course, trim):
    get = spec.get
    if w.L < 1.7:
        return
    bays = max(1, min(get('bays') or 99, round(w.L / pitch))) if w.L > 7 else max(1, round(w.L / pitch))
    level = lambda f: plinth + (ground + storey * (f - 1) if f else 0)
    main = w.L > 7
    if kind in ('office', 'glass'):
        for f in range(floors):
            if f == 0 and get('shop'):
                for c in range(max(1, int(w.L / 2.6))):
                    put('Shopfront', w, (c + .5) * w.L / max(1, int(w.L / 2.6)), plinth - .2, trim)
                continue
            for c in range(bays):
                z = level(f) + (.12 if kind == 'glass' else .95)
                put('Glass bay', w, w.L * (c + .5) / bays, z, trim, 0, w.L / bays / 1.5, (storey - .25) / 1.6 if kind == 'glass' else 1.1)
        return
    if not get('shop'):
        w.box(course, 0, w.L, plinth - .1, plinth + .08, 0, .1)
    if kind == 'old':
        for f in range(1, floors):
            w.box(course, 0, w.L, level(f) - .12, level(f) + .1, 0, .2 if f == 1 else .1)
        if get('rustic', True):                                                # joints of the stone ground floor
            joint = stone('brown')
            for k in range(1, int(ground / .52)):
                w.face(joint, 0, w.L, plinth + k * .52, plinth + k * .52 + .05, .012)
        if main and get('quoins', True):
            for k in range(int((top - plinth - ground) / .9)):
                d = .62 if k % 2 else .42
                z = plinth + ground + .15 + k * .9
                w.box(course, .02, d, z, z + .42, 0, .06)
                w.box(course, w.L - d, w.L - .02, z, z + .42, 0, .06)
    elif get('band'):
        for f in range(1, floors):
            w.face(stone(get('band')), 0, w.L, level(f) - .1, level(f) + .85, .02)
    erkers = [e * w.L for e in get('erker', ())] if main else []
    types = get('win', ('Window arch' if get('arch') else 'Window', 'Window cap', 'Window cap', 'Window')) if kind == 'old' else get('win', ('Window plain',))
    door = bays // 2 if main and not get('nodoor') else -1
    span = w.L / bays
    for c in range(bays):
        u = w.L * (c + .5) / bays
        for f in range(floors):
            z = level(f) + (1.0 if kind == 'old' else .9)
            if f and any(abs(u - e) < 1.75 for e in erkers):
                continue
            if f == 0 and c == door:
                put('Portal' if kind == 'old' else 'Door', w, u, plinth - .55 if kind == 'old' else plinth - .3, trim)
                continue
            if f == 0 and get('shop') and w.L > 4:
                put('Shopfront', w, u, plinth - .35, trim, 0, min(1.15, span / 2.75))
                continue
            t = types[min(f, len(types) - 1)] if f < floors - 1 or kind != 'old' or len(types) >= floors else types[-1]
            short = .88 if f == floors - 1 and kind == 'old' else 1
            if kind == 'old' and span > 2.5 and (get('pairs') == 'all' or get('pairs') and c % 2 == get('pairs') % 2):
                for s in (-.62, .62):
                    put(t, w, u + s, z, trim, 0, .78, short)
            else:
                put(t, w, u, z, trim, 0, min(1.1, span / 1.75), short)
        if kind == 'old' and c != door:
            put('Cellar window', w, u, .25, trim)
    for e in erkers:
        erker(w, e, spec, floors, level, top, course, trim)
    if main:
        for pos, f, t in get('balcony', ()):
            z = level(f) + (.06 if kind == 'old' else .1)
            put('Balcony ' + t, w, pos * w.L, z, trim if t != 'solid' else get('parapet', trim))
        for pos in get('gable', ()):
            put(get('gablepart', 'Gable'), w, pos * w.L, top + .12, trim, .1)


def erker(w, u, spec, floors, level, top, course, trim):
    "bay window from the first floor to the eaves, with slanted cheeks"
    get, g = spec.get, w.g
    half, deep, lo, hi = get('erkerhalf', 1.35), .85, level(1) - .3, top + (.0 if not get('erkertop') else get('erkertop'))
    m = stone(get('erkerwall', spec.get('wall', 'cream')))
    a, b, c, d = (u - half - .5, 0), (u - half, deep), (u + half, deep), (u + half + .5, 0)
    for (p, q), (r, s) in ((a, b), (b, c), (c, d)):
        face(g, m, w.p(p, lo, q), w.p(r, lo, s), w.p(r, hi, s), w.p(p, hi, q))
    face(g, course, w.p(d[0], lo, 0), w.p(c[0], lo, deep), w.p(b[0], lo, deep), w.p(a[0], lo, 0))
    face(g, course, w.p(a[0] + .4, lo - .8, 0), w.p(d[0] - .4, lo - .8, 0), w.p(c[0], lo, deep), w.p(b[0], lo, deep))
    cap = roofing(spec.get('tiles', 'slate'))
    peak = hi + 1.1
    for (p, q), (r, s) in ((a, b), (b, c), (c, d)):
        face(g, cap, w.p(p, hi, q), w.p(r, hi, s), w.p(u, peak, 0))
    for f in range(1, floors):
        z = level(f)
        w.box(course, u - half - .05, u + half + .05, z - .12, z + .1, deep - .02, deep + .1)
        wide = 2 if half > 1.2 else 1
        for s in ((-.62, .62) if wide == 2 else (0,)):
            put('Window', w, u + s, z + 1.0, trim, deep, .82, .95 if f < floors - 1 else .86)


def covering(g, ring, sides, spec, kind, top, centre, wall, ws, side_wall, trim):
    get = spec.get
    form, tiles = get('roof', 'mansard' if kind == 'old' else 'hip'), roofing(get('tiles', 'slate'))
    n = len(ring)
    if form == 'flat':
        for w in ws:
            w.box(stone(trim), 0, w.L, top, top + .55, -.25, .03)
            w.face(stone(trim), w.L, 0, top, top + .55, -.25)
        flat(g, roofing('gravel'), [tuple(p) for p in ring], top + .1)
        return
    if form == 'gable':                                                      # ridge at right angles to the street
        k = max((i for i in range(n) if sides[i] == 'front'), key=lambda i: ws[i].L, default=0)
        d, o = ws[k].d, ws[k].n
        us, vs = [(p - ws[k].a).dot(d) for p in ring], [(p - ws[k].a).dot(-o) for p in ring]
        u0, u1, v1, rise = min(us), max(us), max(vs), (max(us) - min(us)) * .36
        P = lambda u, v, z: (*(ws[k].a + d * u - o * v), z)
        m = (u0 + u1) / 2
        face(g, wall, P(u0, 0, top), P(u1, 0, top), P(m, 0, top + rise))
        face(g, side_wall, P(u1, v1, top), P(u0, v1, top), P(m, v1, top + rise))
        for s, e in ((u0, -1), (u1, 1)):
            q = [P(s + e * .6, -.7, top - .4), P(m, -.7, top + rise + .1), P(m, v1 + .3, top + rise + .1), P(s + e * .6, v1 + .3, top - .4)]
            face(g, tiles, *(q if e > 0 else q[::-1]))
            face(g, stone('brown'), *[(x, y, z - .12) for x, y, z in (q[::-1] if e > 0 else q)])
        put('Window', ws[k], m, top + rise * .18, trim, 0, .85, .62)
        return
    steps = {'mansard': ((-.45, .06), (1.0, 2.5), (3.4, 3.5)), 'hip': ((-.5, .02), (2.6, 1.75), (5.2, 3.4)), 'low': ((-.5, .04), (2.6, .85), (5, 1.6)),
             'steep': ((-.45, .06), (2.2, 3.0), (4.2, 5.6))}[form]
    last, z0 = ring, top
    for d, z in steps:
        scale, r = 1, None
        while r is None and scale > .12:                                       # a narrow wing gets a smaller roof of the same slope
            r = inset(ring, [0 if s == 'party' else d * scale for s in sides])
            scale *= .8
        if r is None:
            break
        z1 = top + z * scale / .8
        if z1 <= z0 and last is not ring:
            break
        for i in range(n):
            j = (i + 1) % n
            m = stone(trim) if last is ring else side_wall if sides[i] == 'party' else tiles
            q = [(*last[i], z0), (*last[j], z0), (*r[j], z1), (*r[i], z1)]
            if (V(q[0]) - V(q[3])).length + (V(q[1]) - V(q[2])).length > .05:
                face(g, m, *q[:3])
                face(g, m, q[0], q[2], q[3])
        last, z0 = r, z1
    flat(g, tiles, [tuple(p) for p in last], z0)
    reach, up = (.35, .55) if form == 'mansard' else (1.7, 1.18)
    part = get('dormer', 'Dormer' if form in ('mansard', 'steep') else 'Skylight')
    if part == 'Skylight' and form in ('mansard', 'steep'):
        part = 'Dormer flat'
    for w, s in zip(ws, sides):
        if s != 'front' or w.L < 5:
            continue
        count = get('dormers', round(w.L / 4.6) if form in ('mansard', 'steep') else round(w.L / 6) if form == 'hip' else 0)
        busy = [p * w.L for p in (*get('gable', ()), *get('erker', ()))]
        for c in range(count):
            u = w.L * (c + .5) / count
            if all(abs(u - b) > 2.3 for b in busy) and 1 < u < w.L - 1:
                put(part, w, u, top + up, get('dormertrim', trim), -reach)
    for k in range(2):                                                         # chimneys near the party walls
        w = ws[int(pick(centre.x, k) * n)]
        q = w.a.lerp(centre, .62)
        placed.append((g, 'Chimney', (q.x, q.y, z0 - .5), math.atan2(w.d.y, w.d.x), 1, 1, 'brick'))


def turret(g, ring, angle, spec, floors, plinth, ground, storey, top, wall, course, trim):
    "corner turret on the vertex that lies furthest in a compass direction"
    get, way = spec.get, V((math.sin(math.radians(angle)), math.cos(math.radians(angle))))
    c = max(ring, key=lambda p: p.dot(way)) - way * .55
    r, lo, hi = get('radius', 1.75), plinth + ground - .2, top + get('rise', 1.2)
    corner = [(c.x + r * math.cos(math.pi * (k + .5) / 4), c.y + r * math.sin(math.pi * (k + .5) / 4)) for k in range(8)]
    turning(g, course, c.x, c.y, [(.3, lo - 1.4), (r * 1.02, lo)], 8, False)
    for a, b in zip(corner, corner[1:] + corner[:1]):
        w = Wall(g, a, b)
        w.face(wall, 0, w.L, lo, hi)
        for f in range(1, floors + 1):
            w.box(course, 0, w.L, min(plinth + ground + storey * (f - 1), hi) - .15, min(plinth + ground + storey * (f - 1), hi) + .1, 0, .12)
        if w.n.dot(way) > .3:
            for f in range(1, floors):
                put('Window', w, w.L / 2, plinth + ground + storey * (f - 1) + 1.0, trim, 0, min(1, w.L / 1.75), .95)
    m = roofing(get('towerroof', spec.get('tiles', 'slate')))
    shape = {'cone': [(1.18, 0), (.85, .9), (0, 5.0)], 'dome': [(1.15, 0), (1.12, .5), (.95, 1.5), (.6, 2.3), (.3, 2.6), (.3, 3.2), (.42, 3.3), (0, 4.4)],
             'cap': [(1.15, 0), (.8, .9), (0, 1.5)]}[get('hat', 'cone')]
    turning(g, m, c.x, c.y, [(q * r, hi + z * r / 1.75) for q, z in shape], 8, False)


# ---- houses with surveyed roofs ------------------------------------------------------------------------------------------------------------------------------------
PLINTH = .45


def plane(poly):
    "normal and offset of a surveyed roof surface, normal upwards"
    n = V((0, 0, 0))
    for a, b in zip(poly, poly[1:] + poly[:1]):
        n += V(((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])))
    n = n.normalized() if n.length > 1e-6 else V((0, 0, 1))
    n = -n if n.z < 0 else n
    c = sum((V(p) for p in poly), V((0, 0, 0))) / len(poly)
    return n, n.dot(c)


def ccw(poly):
    return poly if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) > 0 else poly[::-1]


def surveyed(h, everyone, track, spec):
    """House whose walls and roofs come from the state survey's measured model; windows go wherever they fit on a free wall.

    use: home, old, office, works, parking or church; wall, base, trim, side: stones; win: window of the upper floors; ground: window of the ground floor;
    shop; storey; pitch; balcony; band: spandrels of offices; cover: roof colour; eaves: colour under the eaves; dormers; door; blank;
    town: house in a row, whose shops, erker, gable and side (stone of the other walls) look at the tracks; courses: a cornice at every floor;
    verge: how far the roof hangs over the gables;
    win may name one window per floor; balconies: (position, floor, type) on the front"""
    get, g = spec.get, h['address']
    ring = [V(p) for p in h['ring']]
    use, trim = get('use', 'home'), get('trim', get('wall', 'cream'))
    wall, base = stone(get('wall', 'cream')), stone(get('base', get('wall', 'cream')))
    foot = stone(get('plinth', 'concrete'))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        w = Wall(g, a, b)
        face(g, foot, w.p(0, -20), w.p(w.L, -20), w.p(w.L, PLINTH), w.p(0, PLINTH))
    flat(g, foot, [tuple(p) for p in ring], PLINTH)
    roofs = [(k, ccw(r), *plane(r)) for k, part in enumerate(h['parts']) for r in part['roofs']]
    top = max(p[2] for _, r, _, _ in roofs for p in r)
    others = [o for o in everyone if o is not h and min(math.dist(p, ring[0]) for p in o['ring']) < 120]
    reach = {id(o): max((p[2] for part in o.get('parts', ()) for r in part['roofs'] for p in r), default=99) for o in others}

    def height(x, y):
        "highest roof of this house above a point"
        return max(((d - n.x * x - n.y * y) / n.z for _, r, n, d in roofs if n.z > .15 and within((x, y), r)), default=-1)

    def taken(x, y, z):
        return height(x, y) > z or any(within((x, y), o['ring']) and reach[id(o)] > z - 1 for o in others)

    eaves, longest = roofing(get('eaves', 'brown')), []
    for k, r, n, d in roofs:
        cover = roofing(get('cover') or h['parts'][k]['cover'])
        level = n.z > .985
        xy, m = [V(p[:2]) for p in r], len(r)
        free = []
        for a, b in zip(xy, xy[1:] + xy[:1]):
            e = b - a
            q = (a + b) / 2 + V((e.y, -e.x)).normalized() * .3 if e.length > .05 else a
            z = (d - n.x * (a.x + b.x) / 2 - n.y * (a.y + b.y) / 2) / n.z if n.z > .15 else 0
            slope = math.sqrt(1 - n.z * n.z) / max(n.z, .15)                     # across a ridge the other side has already dropped
            free.append(e.length > .05 and n.z > .15 and not taken(q.x, q.y, z - .35 - .3 * slope * 1.6))
        if level or n.z <= .15:
            face(g, cover, *r) if m < 5 else flat(g, cover, [tuple(p) for p in xy], sum(p[2] for p in r) / m)
            if level:
                for (a, b), out in zip(zip(xy, xy[1:] + xy[:1]), free):
                    if out and (b - a).length > .4:
                        w = Wall(g, a, b)
                        z = sum(p[2] for p in r) / m
                        w.box(stone(get('rim', trim)), 0, w.L, z - .25, z + .4, -.28, .05)
                        w.face(stone(get('rim', trim)), w.L, 0, z, z + .4, -.28)
            continue
        o = inset(xy, [-(.45 if abs(r[i][2] - r[(i + 1) % m][2]) < .3 else get('verge', .45)) if f else 0 for i, f in enumerate(free)]) if min((b - a).length for a, b in zip(xy, xy[1:] + xy[:1])) > .05 else None
        o = o if o and max((p - q).length for p, q in zip(o, xy)) < 1.4 else xy
        lift = lambda p, up: (p.x, p.y, (d - n.x * p.x - n.y * p.y) / n.z + up)
        flat_faces(g, cover, [lift(p, .08) for p in o])
        flat_faces(g, eaves, [lift(p, -.12) for p in o], True)
        for i in range(m):
            j = (i + 1) % m
            if free[i]:
                face(g, eaves, lift(o[i], -.12), lift(o[j], -.12), lift(o[j], .08), lift(o[i], .08))
        for i in range(m):                                                     # a level edge with the roof rising behind it carries the dormers
            j, e = (i + 1) % m, xy[(i + 1) % m] - xy[i]
            if free[i] and e.length > 5 and abs(r[i][2] - r[j][2]) < .2:
                longest.append((e.length, Wall(g, xy[i], xy[j]), r[i][2], math.sqrt(1 - n.z * n.z) / n.z, max(p[2] for p in r) - r[i][2], xy))
    storey = get('storey') or {'home': 2.8, 'old': 3.3, 'office': 3.45, 'works': 4.4, 'parking': 2.75, 'church': 9}[use]
    walls = []
    for k, part in enumerate(h['parts']):
        for q in part['walls']:
            n = V((0, 0, 0))
            for a, b in zip(q, q[1:] + q[:1]):
                n += V(a).cross(V(b))
            if n.length < .4 or abs(n.normalized().z) > .2:
                continue
            n = V(n.normalized()[:2]).normalized()
            d = V((-n.y, n.x))
            us = [V(p[:2]).dot(d) for p in q]
            a = min(q, key=lambda p: V(p[:2]).dot(d))
            w = Wall(g, V(a[:2]), V(a[:2]) + d * max(max(us) - min(us), .01))
            shape = [(u - min(us), max(p[2], PLINTH)) for u, p in zip(us, q)]
            if max(z for _, z in shape) - PLINTH < .1 or w.L < .08:
                continue
            pts = [w.p(u, z) for u, z in shape]
            flat_faces(g, wall if not get('side') or faces_track(ring, n, track) else stone(get('side')), pts)
            walls.append((w, shape, k))
    centre = sum(ring, V((0, 0))) / len(ring)
    if not get('blank'):
        openings(h, spec, walls, taken, use, storey, trim, base, track)
    if use in ('home', 'old') and longest:
        ordered = sorted(longest, key=lambda e: -e[0])
        if get('crossgable'):                                                  # gable over the entrance on the side away from the platforms
            half, high, *panes = get('crossgable')
            side = max(ordered[:2], key=lambda e: (nearest(V(e[1].p(e[0] / 2, 0)[:2]), track) - centre_of(ring)).dot(e[1].n))
            cross_gable(g, side, half, high, wall, h['parts'][0]['cover'] if not get('cover') else get('cover'), eaves, trim, *panes)
        for L, w, z, slope, rise, xy in ordered[:2]:
            if slope < .35 or rise < 2.2:
                continue
            steep = slope > .75 and rise > 3.2
            part = get('dormer') or ('Dormer' if steep and pick(h['id'] % 991, 3) < .6 else 'Skylight')
            count = get('dormers', max(1, round(L / (4.6 if part == 'Dormer' else 5.5))))
            r = min(1.5, rise / slope * .35)
            for c in range(count):
                u = L * (c + .5) / count
                if not all(within(w.p(u + s, 0, -r - back)[:2], xy) for s in (-1, 1) for back in (0, 1.5)):
                    continue                                                   # would stick out over a hip
                if get('crossgable') and w is side[1] and abs(u - L / 2) < half + 1:
                    continue
                if part == 'Skylight':
                    put(part, w, L * (c + .5) / count, z + slope * r + .1, trim, -r, 1, slope / .558)
                else:
                    put(part, w, L * (c + .5) / count, z + slope * r - .1, trim, -r)
        peak = max((p for _, r, n, _ in roofs if n.z < .985 for p in r), key=lambda p: p[2])
        q = V(peak[:2]).lerp(centre, .45)
        z = height(q.x, q.y)
        if z > 3:
            placed.append((g, 'Chimney', (q.x, q.y, z - .8), pick(h['id'] % 97) * 3, .8, 1, 'brick'))
    return dict(ring=ring, top=top, centre=centre, g=g, front=list(range(len(ring))))


def faces_track(ring, n, track):
    way = nearest(centre_of(ring), track) - centre_of(ring)
    return way.length > .1 and n.dot(way.normalized()) > .5


def centre_of(ring):
    return sum(ring, V((0, 0))) / len(ring)


def cross_gable(g, side, half, high, wall, cover, eaves, trim, panes=2):
    "gable flush with the wall below; its roof runs back into the main roof"
    L, w, z, slope, _, _ = side
    u, deep = L / 2, high / slope
    face(g, wall, w.p(u - half, z - .3, .06), w.p(u + half, z - .3, .06), w.p(u + half, z, .06), w.p(u, z + high, .06), w.p(u - half, z, .06))
    for s in (-1, 1):
        k = .5 / half
        a, b, c = w.p(u + s * (half + .5), z - high * k + .1, .6), w.p(u, z + high + .1, .6), w.p(u, z + high + .1, -deep)
        q = w.p(u + s * (half + .5), z - high * k + .1, .4)
        for m, pts in ((roofing(cover), (a, b, c, q)), (eaves, [(x, y, h - .16) for x, y, h in (a, b, c, q)][::-1])):
            face(g, m, *(pts if s < 0 else pts[::-1]))
        rim = [a, b, (b[0], b[1], b[2] - .2), (a[0], a[1], a[2] - .2)]
        face(g, eaves, *(rim if s > 0 else rim[::-1]))
    for x in (-.75, .75) if panes == 2 else (0,):
        put('Window', w, u + x, z + .55, trim, .06, .8, .85)


def flat_faces(g, m, pts, back=False):
    "a plane polygon in space, triangulated where it is not convex"
    if len(pts) == 3:
        face(g, m, *(pts[::-1] if back else pts))
        return
    n = V((0, 0, 0))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += V(a).cross(V(b))
    for t in tessellate_polygon([[V(p) for p in pts]]):
        q = [pts[i] for i in t]
        turn = (V(q[1]) - V(q[0])).cross(V(q[2]) - V(q[0]))
        if turn.length > 1e-5:
            face(g, m, *(q if (turn.dot(n) > 0) != back else q[::-1]))


def openings(h, spec, walls, taken, use, storey, trim, base, track):
    "windows, doors and balconies on every wall that has nothing in front of it"
    get, seed = spec.get, h['id'] % 991
    pitch = get('pitch') or {'home': 2.9, 'old': 2.7, 'office': 3.1, 'works': 4.6, 'parking': 99, 'church': 3.4}[use]
    outer = [(w, s, k) for w, s, k in walls if w.L > 2.4 and not taken(*w.p(w.L / 2, 0, .5)[:2], PLINTH + 1)]
    entry = max(outer, key=lambda e: min(e[0].L, 12) * (.6 + pick(seed, e[0].a.x)), default=(None,))[0]
    for i, (w, shape, k) in enumerate(walls):
        if w.L < (.7 if use == 'office' else 1.0):
            continue
        narrow = w.L < 1.8                                                     # one piece of a curved wall
        if narrow and use not in ('office', 'works') and i % 2:
            continue
        top = max(z for _, z in shape)
        crest = [u for u, z in shape if top - z < .3]
        eave = top if max(crest) - min(crest) > .4 * w.L else min((z for _, z in shape if z > PLINTH + 1), default=top)
        gable = top - eave > 1.2
        full = lambda u, z, a, b: all(within(p, shape) for p in ((u - a, z), (u + a, z), (u + a, z + b), (u - a, z + b)))
        clear = lambda u, z: not taken(*w.p(u, 0, .5)[:2], z)
        low = min(z for _, z in shape)
        if use == 'parking':
            for f in range(int((top - PLINTH) / storey)):
                z = PLINTH + f * storey + 1.05
                if z > low and full(w.L / 2, z, w.L / 2 - .5, storey - 1.4) and clear(w.L / 2, z):
                    w.face(stone('dark'), .4, w.L - .4, z, z + storey - 1.35, .03)
            continue
        if use == 'church':
            n = max(1, int((w.L - 1) / pitch))
            for c in range(n if w.L > 3 else 0):
                u = w.L * (c + .5) / n
                size = min(2.4, (min(z for _, z in shape if z > PLINTH + .1) - 3) / 2) if any(z > PLINTH + .1 for _, z in shape) else 0
                if size > .5 and full(u, PLINTH + 1.6, .7, 2.2 * size) and clear(u, PLINTH + 2):
                    put('Window arch', w, u, PLINTH + 1.6, trim, 0, .85, size)
            continue
        floors = max(1, round((eave - PLINTH - .1) / storey)) if use != 'home' or not h['levels'] else max(1, round((eave - PLINTH) / 2.8))
        step = (eave - PLINTH) / floors
        step = step if 2.3 < step < storey * 1.35 else storey
        glass = use in ('office', 'works')
        if get('base') and w.L > .3 and low < PLINTH + .1 and full(w.L / 2, PLINTH + .02, w.L / 2 - .02, step - .1):
            w.face(base, 0, w.L, PLINTH, PLINTH + step, .015)
            w.box(stone(trim), 0, w.L, PLINTH + step - .08, PLINTH + step + .12, 0, .1)
        n = max(1, round((w.L - (.2 if glass else .7)) / pitch))
        front = not get('town') or faces_track([V(p) for p in h['ring']], w.n, track)
        eaves_low = min((z for _, z in shape if z > PLINTH + 1), default=top)     # lowest point of the eaves
        whole = low < PLINTH + .1 and top - eaves_low < 1.6 and full(w.L / 2, PLINTH + .02, w.L / 2 - .02, eaves_low - PLINTH - .1) and clear(w.L / 2, PLINTH + step + 1)
        if get('courses') and whole:
            for f in range(2 if get('base') else 1, floors):
                w.box(stone(trim), 0, w.L, PLINTH + f * step - .1, PLINTH + f * step + .08, 0, .09)
            if top - eaves_low < .3:
                w.box(stone(trim), 0, w.L, eave - .3, eave - .02, 0, .22)
        bays = [e * w.L for e in get('erker', ())] if get('town') and front and whole and w.L > 7 and floors > 2 else []
        for e in bays:
            erker(w, e, spec, floors, lambda f: PLINTH + f * step, eaves_low - .1, stone(trim), trim)
        if get('town') and front and whole and w.L > 7 and not gable:
            for e in get('gable', ()):
                put(get('gablepart', 'Gable'), w, e * w.L, eaves_low + .1, trim, .12)
        if front and whole and w.L > 7:
            for e, f, part in get('balconies', ()):
                if f < floors and clear(e * w.L, PLINTH + f * step + .5):
                    put('Balcony ' + part, w, e * w.L, PLINTH + f * step + .06, trim)
        for f in range(floors + (2 if gable and not glass else 0)):
            z = PLINTH + f * step
            if z + 1 < low:
                continue
            shop = f == 0 and get('shop') and w.L > 5 and front
            if get('band') and glass and full(w.L / 2, z + .1, w.L / 2 - .05, .7) and clear(w.L / 2, z + .4):
                w.face(stone(get('band')), .02, w.L - .02, z + .05, z + .85, .02)
            spots = [w.L * (c + .5) / n for c in range(n)]
            if f >= floors:
                m = (max(crest) + min(crest)) / 2
                spots = [m - 1.1, m + 1.1] if f == floors else [m]
            for c, u in enumerate(spots):
                if not clear(u, z + 1.5) or f and any(abs(u - e) < 1.9 + .3 * w.L / n for e in bays):
                    continue
                if shop:
                    if full(u, z + .1, min(1.25, w.L / n / 2), 2.4):
                        put('Shopfront', w, u, z - .15, trim, 0, w.L / n / 2.6, min(1, (step - .1) / 3.1))
                    continue
                if w is entry and f == 0 and c == n // 2 and not get('nodoor') and full(u, z + .1, .7, 2.2):
                    put('Portal' if use == 'old' and get('portal') else 'Door', w, u, z - .2, trim)
                    continue
                if glass:
                    tall = min(step - 1.25, 1.9) if use == 'office' else min(step - 2.2, 1.5)
                    if tall > .5 and full(u, z + .9, w.L / n * .42, tall) and (use == 'office' or pick(seed, c, f, w.a.x) < .75):
                        put('Glass bay', w, u, z + (.95 if use == 'office' else 1.9), trim, 0, w.L / n / (1.5 if use == 'office' else 1.9), tall / 1.6)
                    continue
                kind = get('ground') if f == 0 and get('ground') else get('win') or 'Window plain'
                kind = kind if isinstance(kind, str) else kind[min(f, len(kind) - 1)]
                wide = {'Window plain': .8, 'Window shutters': 1.15}.get(kind, .72)
                tall = 1.45 if wide > .75 else 2.1
                sz = min(1, (step - .95) / tall)
                sx = min(1, w.L / n / 2 / wide * .94)
                if kind == 'Window plain':
                    sx *= (.72, 1, 1.12)[int(pick(seed, c, 5) * 3)] if use == 'home' else 1
                    sx = min(sx, w.L / n / 1.7)
                sill = z + min(.9, step - tall * sz - .12)
                if full(u, sill, wide * sx + (.0 if narrow else .12), tall * sz + .1):
                    put(kind, w, u, sill, trim, 0, sx, sz)
        if use == 'home' and get('balcony', h['levels'] >= 3) and w.L > 8 and w.n.y < -.55 and not gable:
            for f in range(1, floors):
                for pos in ((.25, .75) if w.L > 15 else (.5,)):
                    u, z = pos * w.L, PLINTH + f * step
                    if z > low and full(u, z + .1, 1.6, 1.2) and clear(u, z + .5) and not taken(*w.p(u, 0, 2.0)[:2], z - 1):
                        put('Balcony solid', w, u, z + .08, get('parapet', trim))


# ---- whole street ------------------------------------------------------------------------------------------------------------------------------------------------------
def link_parts(collections):
    "one mesh per part; every copy is a linked object whose first material slot carries its own stone"
    fixed = {GL: mat('Window glass', (.055, .075, .09), .12, .3), SASH: mat('White sashes', (.70, .70, .67), .6), IRON: mat('Dark metal', (.075, .08, .085), .5, .4),
             DOOR: mat('Oak doors', (.12, .06, .032), .7), ROLL: mat('Zinc and shutters', (.33, .335, .335), .7),
             SHUT: mat('Painted shutters', (.17, .075, .05), .8)}
    meshes = {}
    for name, p in PARTS.items():
        mesh = bpy.data.meshes.new('Part · ' + name)
        mesh.from_pydata(p.vs, [], p.fs)
        slots = [T] + sorted(set(p.ms) - {T})
        for s in slots:
            mesh.materials.append(stone('cream') if s == T else fixed[s])
        mesh.polygons.foreach_set('material_index', [slots.index(m) for m in p.ms])
        mesh['far'] = FAR.get(name, '' if name in GONE or name.startswith('Far') else name)
        meshes[name] = mesh
    spare = bpy.data.collections.new('Shared parts')
    bpy.context.scene.collection.children.link(spare)
    spare.hide_render = True
    for i, (name, mesh) in enumerate(meshes.items()):
        ob = bpy.data.objects.new('Part · ' + name, mesh)
        ob.location = (-8 + i % 6 * 5, -700 - i // 6 * 6, 0)
        spare.objects.link(ob)
    for g, part, at, yaw, sx, sz, trim in placed:
        ob = bpy.data.objects.new(part, meshes[part])
        ob.matrix_world = Matrix.LocRotScale(V(at), Matrix.Rotation(yaw, 3, 'Z'), V((sx, 1, sz)))
        ob.material_slots[0].link = 'OBJECT'
        ob.material_slots[0].material = stone(trim)
        collections[g].objects.link(ob)


def street(name, title, specs, special=None, cameras=(), source=''):
    data = json.loads((ROOT / 'tools/street-houses.json').read_text())[name]
    start(title)
    for s in (colours, PARTS):
        s.clear()
    placed.clear()
    make_parts()
    everyone, records, names = data['houses'], {}, set()
    for h in everyone:                                                         # wings of one address stay separate houses
        label = h['address'] or f"House {h['id']}"
        h['address'] = label if label not in names else f"{label} ({h['id']})"
        names.add(h['address'])
    for h in everyone:
        spec = specs(h)
        if spec is None:
            continue
        records[h['address']] = surveyed(h, everyone, data['track'], spec) if 'parts' in h else house(h, everyone, data['track'], spec)
        records[h['address']]['id'] = h['id']
        if special:
            special(h, records[h['address']])

    def extras(collections):
        link_parts(collections)
        for g, r in records.items():
            collections[g]['osm'] = r['id']
            collections[g]['outline'] = [c for p in r['ring'] for c in p]
            collections[g]['front'] = r['front']
    finish(name, tuple(data['origin']), 'Outlines © OpenStreetMap contributors, ODbL' + source, cameras, ground=(.19, .19, .185), extras=extras)
    print('HOUSES', len(records), 'COPIES', len(placed))


def number(address, road):
    m = re.fullmatch(re.escape(road) + r' (\d+)([A-Za-z]?).*', address)
    return m and m[1] + m[2].upper()
