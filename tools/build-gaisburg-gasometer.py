"""Build the Gaisburg gas holder from its OpenStreetMap outline; details follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, mat, plinth, start

start('Gaisburg gas holder')

# OSM way 13866573, © OpenStreetMap contributors (ODbL): 33.5 m radius, 102.5 m high with a 4 m domed roof.
N, R, EAVES, RISE = 24, 33.6, 98.5, 4.0
SHEET = [mat(f'Grey sheet metal {i}', c, .55, .25) for i, c in enumerate(((.47, .49, .50), (.42, .44, .46)))]
GROOVE = mat('Sheet metal grooves', (.24, .26, .28), .7, .2)
STEEL = mat('Blue-grey steelwork', (.20, .235, .265), .55, .4)
DECK = mat('Walkway grating', (.11, .125, .14), .8, .3)
ROOF = mat('Roof sheets', (.36, .38, .39), .7, .2)
SHAFT = mat('Lift shaft panels', (.50, .53, .56), .5, .2)
PANE = mat('Small windows', (.05, .07, .09), .2, .2)
BASE = mat('Concrete ring', (.33, .32, .30), .9)

at = lambda a, r, z: (r * math.cos(a), r * math.sin(a), z)
corners = [2 * math.pi * (i + .5) / N for i in range(N)]
ring = [at(a, R, 0)[:2] for a in corners]
decks = [16.4 * k for k in range(1, 6)] + [90.4]

G = 'Shell'
sides = [Wall(G, ring[i], ring[(i + 1) % N]) for i in range(N)]
for i, w in enumerate(sides):
    w.face(BASE, 0, w.L, 0, 1.2, .35)
    w.shelf(BASE, 0, w.L, 1.2, 0, .35, up=True)
    w.face(SHEET[i % 2], 0, w.L, 1.2, EAVES)
    z = 2.6
    while z < EAVES - .4:                               # overlapping sheets
        w.face(GROOVE, .3, w.L - .3, z, z + .16, .05)
        z += 1.64
    w.face(SHEET[0], 0, w.L, 90.6, EAVES, .14)          # smoother band under the eaves
    for u in (.3, .7):
        w.face(PANE, w.L * u - .8, w.L * u + .8, 94, 95, .17)
    beam(G, STEEL, w.p(0, 0, .1), w.p(0, EAVES + .3, .1), .5)
    w.box(STEEL, 0, w.L, EAVES, EAVES + .5, -.2, .5)
plinth(G, BASE, ring, 5)

G = 'Walkways'
for z in decks:
    for w in sides:
        w.shelf(DECK, -.15, w.L + .15, z, 0, 1.25, up=True)
        w.shelf(DECK, -.15, w.L + .15, z - .25, 0, 1.25)
        w.face(STEEL, -.15, w.L + .15, z - .25, z, 1.25)
        for h in (.55, 1.1):
            beam(G, STEEL, w.p(-.15, z + h, 1.2), w.p(w.L + .15, z + h, 1.2), .07)
        for k in range(4):
            beam(G, STEEL, w.p(w.L * k / 4, z, 1.2), w.p(w.L * k / 4, z + 1.1, 1.2), .07)
        beam(G, STEEL, w.p(0, z - 1.3, .1), w.p(0, z - .2, 1.2), .14)
levels = [1.2, *decks, EAVES + .5]
for k, (z0, z1) in enumerate(zip(levels, levels[1:])):  # one flight per tier, climbing around the tank
    run = 3 if z1 - z0 > 10 else 2
    a0 = corners[(2 + 3 * k) % N]
    n = run * 5
    step = lambda t: (a0 + 2 * math.pi * run / N * t, z0 + (z1 - z0) * t)
    for j in range(n):
        (a, za), (b, zb) = step(j / n), step((j + 1) / n)
        for r in (R + .25, R + 1.15):
            beam(G, STEEL, at(a, r, za), at(b, r, zb), .1, .3)
            if r > R + 1:
                beam(G, STEEL, at(a, r, za + 1.05), at(b, r, zb + 1.05), .07)
                beam(G, STEEL, at(a, r, za), at(a, r, za + 1.05), .06)
        face(G, DECK, at(a, R + .25, za), at(a, R + 1.15, za), at(b, R + 1.15, zb), at(b, R + .25, zb))

G = 'Roof'
rows = [(r, EAVES + .3 + RISE * (1 - (r / R) ** 2)) for r in (R, 27, 20, 13, 6.2)]
for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
    for i in range(N):
        a, b = corners[i], corners[(i + 1) % N]
        face(G, ROOF, at(a, r0, z0), at(b, r0, z0), at(b, r1, z1), at(a, r1, z1))
        beam(G, STEEL, at(a, r0, z0 + .05), at(a, r1, z1 + .05), .16)
lantern = [at(a, 6.4, 0)[:2] for a in corners]
top = rows[-1][1]
for i in range(N):
    w = Wall(G, lantern[i], lantern[(i + 1) % N])
    w.face(SHEET[1], 0, w.L, top - .3, top + 2.4)
    w.face(PANE, .25, w.L - .25, top + .7, top + 1.7, .04)
    w.box(STEEL, 0, w.L, top + 2.4, top + 2.8, -.1, .5)
flat(G, ROOF, lantern, top + 2.8)
for i in range(N):
    a, b = corners[i], corners[(i + 1) % N]
    for h in (.55, 1.1):
        beam(G, STEEL, at(a, R, EAVES + .5 + h), at(b, R, EAVES + .5 + h), .08)
    beam(G, STEEL, at(a, R, EAVES + .5), at(a, R, EAVES + 1.6), .08)
for k, i in enumerate((3, 9, 15, 21)):                   # roof hatches
    x, y, _ = at(corners[i], 25, 0)
    z = EAVES + .3 + RISE * (1 - (25 / R) ** 2)
    beam(G, SHEET[1], (x, y, z - .3), (x, y, z + 1.4), 2.2)

G = 'Lift shaft'
a = math.radians(197)                                     # west side, seen on the left from the Neckar bridge
out, side = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
half, r0, r1 = 1.5, R - .5, R + 3.0


def tower(z0, z1, grow, m):
    c = [out * (r0 - grow) + side * (half + grow), out * (r0 - grow) - side * (half + grow),
         out * (r1 + grow) - side * (half + grow), out * (r1 + grow) + side * (half + grow)]
    for p, q in zip(c, c[1:] + c[:1]):
        w = Wall(G, p, q)
        w.face(m, 0, w.L, z0, z1)
        z = z0 + 1.6
        while z < z1 - .3:
            w.face(GROOVE, 0, w.L, z, z + .14, .04)
            z += 1.64
    flat(G, ROOF, c, z1)
    flat(G, STEEL, c[::-1], z0)
    return c


tower(-5, 107, 0, SHAFT)
head = tower(107, 111.5, .55, SHAFT)
w = Wall(G, head[2], head[3])
for u in (.3, .7):
    w.face(PANE, w.L * u - .5, w.L * u + .5, 109, 110.2, .06)
eave = [(*head[k], 111.5) for k in range(4)]
crest = [(*(out * (r0 - .8)), 113), (*(out * (r1 + .8)), 113)]
face(G, STEEL, eave[1], eave[2], crest[1], crest[0])
face(G, STEEL, eave[3], eave[0], crest[0], crest[1])
face(G, SHAFT, eave[2], eave[3], crest[1])
face(G, SHAFT, eave[0], eave[1], crest[0])
beam(G, DECK, (*(out * (R - 3)), EAVES + 3.2), (*(out * (R + .6)), EAVES + 3.2), 3.4, .2)
pipe = at(a + .28, R + .7, 0)
beam(G, SHAFT, (pipe[0], pipe[1], 1), (pipe[0], pipe[1], EAVES + 4), .8)

finish('gaisburg-gasometer', '48.7882860, 9.2196875; x east, y north, z = 0 at the ground',
       'Outline and height © OpenStreetMap contributors (ODbL); details estimated from photographs',
       (('1 From the Neckar', (-150, 170, 22), (0, 0, 52), 32), ('2 From the air', (95, -170, 160), (0, 0, 62), 34),
        ('3 Lift and roof', (-95, -40, 96), (0, 0, 99), 40), ('4 At the foot', (-70, 28, 2), (-20, 0, 48), 20)))
