"""Build St. Georg (Hugo Schlösser, 1930) from its OpenStreetMap outline; most heights and the façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, beam, face, finish, flat, hip, mat, outward, settle, start, turned, turning, walls

start('St. Georg Stuttgart')

BRICK = mat('Dark clinker brick', (.165, .08, .058), .92)
BAND = mat('Darker brick bands', (.115, .055, .042), .94)
LIGHT = mat('Lighter brick soldier courses', (.235, .12, .085), .92)
TILE = mat('Brown roof tiles', (.20, .09, .062), .85)
RIB = mat('Tile courses', (.14, .062, .045), .88)
COPPER = mat('Green copper edges', (.20, .30, .25), .7, .2)
STONE = mat('Pale shell limestone', (.46, .42, .34), .92)
SHADE = mat('Limestone in relief', (.34, .305, .245), .94)
CONCRETE = mat('Concrete ledges', (.33, .315, .29), .92)
GLASS = mat('Dark church windows', (.045, .06, .07), .2, .3)
BAR = mat('Steel window bars', (.11, .12, .125), .6, .4)
WHITE = mat('White house windows', (.62, .62, .59), .7)
DOOR = mat('Bronze-grey doors', (.055, .06, .06), .5, .4)
IRON = mat('Dark iron', (.03, .032, .035), .5, .5)

# OSM ways 25871783 and 333633153 with their building parts, © OpenStreetMap contributors (ODbL), metres around
# 48.79688, 9.18192, turned onto the church's axes: x towards Heilbronner Straße, y from the choir to the entrance tower.
X = V((.99707, -.0765))
Y = V((-X.y, X.x))
P = lambda x, y: tuple(X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
box4 = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]    # sides: choir, street, entrance, rear
DEEP, EAVE, RIDGE, LEDGE, DOORSTEP = -4, 16.4, 21.0, 13.0, 3.0


def window(w, u, half, z0, z1, rows=1, cols=1, frame=None, lintel=True, o=0):
    if lintel:
        w.face(LIGHT, u - half - .12, u + half + .12, z1, z1 + .55, o + .03)
        w.box(BAND, u - half - .15, u + half + .15, z0 - .18, z0, o, o + .12)
    if frame:
        w.face(frame, u - half, u + half, z0, z1, o + .04)
    e = .09 if frame else 0
    w.face(GLASS, u - half + e, u + half - e, z0 + e, z1 - e, o + .06)
    for k in range(1, cols):
        x = u - half + 2 * half * k / cols
        w.face(frame or BAR, x - .035, x + .035, z0, z1, o + .08)
    for k in range(1, rows):
        z = z0 + (z1 - z0) * k / rows
        w.face(frame or BAR, u - half, u + half, z - .03, z + .03, o + .08)


def bands(w, z0, z1, step=.75, o=.015):
    "raised brick courses that streak the walls"
    for k in range(int((z1 - z0) / step)):
        w.face(BAND, 0, w.L, z0 + step * k, z0 + step * k + .09, o)


def tiles(g, poly, z0, z1):
    "hipped roof with tile courses"
    r = hip(g, TILE, poly, z0, z1)
    q = [V((*p, z0)) for p in poly]
    if (q[1] - q[0]).length < (q[2] - q[1]).length:
        q = q[1:] + q[:1]
    for a, b, c, d in ((q[0], q[1], r[1], r[0]), (q[2], q[3], r[0], r[1]), (q[1], q[2], r[1], r[1]), (q[3], q[0], r[0], r[0])):
        for k in range(1, 9):
            beam(g, RIB, a.lerp(d, k / 9) + V((0, 0, .03)), b.lerp(c, k / 9) + V((0, 0, .03)), .07, .05)
    if (r[1] - r[0]).length > .3:
        beam(g, RIB, r[0], r[1], .3, .2)


# ---- nave, shallow aisle and entrance block -----------------------------------------------------------------------------------------
N = 'Nave'
for i, w in enumerate(walls(N, box4(-14.6, 2.0, -22.7, 20))):
    w.face(BRICK, 0, w.L, DEEP, EAVE)
    bands(w, .8, EAVE - .5)
    w.box(CONCRETE, -.35, w.L + .35, EAVE - .1, EAVE + .1, 0, .45)
    if i == 1:
        for k in range(6):
            w.box(IRON, 9 + 5 * k, 9.25 + 5 * k, 14.6, 14.9, 0, .25)
        for u in (2.2, 4.9):
            window(w, u, .42, 3.6, 12.6, 9)
    if i == 3:
        for k in range(6):
            window(w, 5.5 + 4.6 * k, .42, 4.4, 12.4, 9)
A = 'Aisle'
for i, w in enumerate(walls(A, box4(1.0, 3.82, -15.9, 15.75))):
    w.face(BRICK, 0, w.L, DEEP, LEDGE)
    bands(w, .8, LEDGE - .4)
    w.box(COPPER, -.1, w.L + .1, LEDGE - .12, LEDGE + .06, 0, .32)
    if i == 1:
        for k in range(6):
            window(w, 2.6 + 4.7 * k, .42, 3.7, 11.0, 8)
        window(w, w.L - 1.5, .5, 3.6, 6.0, 3)
        for k in range(8):
            window(w, 1.8 + 3.7 * k, .62, .75, 1.75, 1, 3, WHITE, False)
        w.box(CONCRETE, 0, w.L, 2.35, 2.55, 0, .3)
a, b, c, d = (P(x, y) for x, y in ((3.95, -16), (3.95, 15.75), (1.95, 15.75), (1.95, -16)))
face(A, COPPER, (*a, LEDGE + .05), (*b, LEDGE + .05), (*c, LEDGE + .75), (*d, LEDGE + .75))
F = 'Entrance block'
for i, w in enumerate(walls(F, box4(-15.6, 5.45, 15.9, 26.9))):
    w.face(BRICK, 0, w.L, DEEP, EAVE)
    bands(w, .8, EAVE - .5)
    w.box(CONCRETE, -.35, w.L + .35, EAVE - .1, EAVE + .1, 0, .45)
    if i == 2:
        for u in (6, 10.5, 15):
            window(w, u, .5, 6.5, 12.5, 7)
        for u in (4, 17):
            window(w, u, .5, 3.4, 5.4, 2)
R = 'Roofs'
tiles(R, box4(-15.1, 2.5, -23.2, 24.5), EAVE + .1, RIDGE)
tiles(R, box4(-16.1, 5.95, 15.4, 27.4), EAVE + .11, RIDGE - 1.3)

# ---- low rooms at the back: sacristy and round chapel --------------------------------------------------------------------------------
S = 'Sacristy and chapel'
sac = [(-13.8, -25.5), (-13.2, -14.6), (-16.1, -14.3), (-15.8, -11.6), (-18.7, -11.4), (-19.9, -25.0)]
chapel = [(-15.8, -11.6), (-15.1, -3.7), (-20.1, -3.3), (-21.3, -4.0), (-22.4, -4.9), (-22.9, -6.6), (-22.7, -8.2), (-22.1, -9.8), (-20.7, -11.2), (-18.7, -11.4)]
for poly, top in ((turned(sac), 8.0), (turned(chapel), 9.2)):
    for w in walls(S, poly):
        w.face(BRICK, 0, w.L, DEEP, top)
        bands(w, 2, top - .3)
        w.box(COPPER, -.3, w.L + .3, top - .15, top + .15, -.1, .3)
        if w.L > 4:
            for k in range(int(w.L / 2.8)):
                window(w, w.L * (k + .5) / int(w.L / 2.8), .5, 4.2, 6.2, 2)
    flat(S, COPPER, poly, top + .1)

# ---- tower ------------------------------------------------------------------------------------------------------------------------------
T = 'Tower'
x0, x1, y0, y1, TOP = -.3, 7.62, 15.73, 23.45, 31.3
ws = walls(T, box4(x0, x1, y0, y1))
for i, w in enumerate(ws):
    c = w.L / 2
    if i == 1:                                         # recessed portal below, wall above it
        for u0, u1 in ((0, c - 2.35), (c + 2.35, w.L)):
            w.face(BRICK, u0, u1, DEEP, 9.4)
        w.face(BRICK, c - 2.35, c + 2.35, DEEP, DOORSTEP)
        w.face(BRICK, 0, w.L, 9.4, TOP)
    else:
        w.face(BRICK, 0, w.L, DEEP, TOP)
    bands(w, 11.2 if i == 1 else 3, 24.6)
    w.box(CONCRETE, -.12, w.L + .12, TOP - .1, TOP + .15, -.2, .25)
    w.face(GLASS, c - .33, c + .33, 24.6, 30, .03)
    for e in (-1, 1):
        w.box(BRICK, c + e * .43 - .1, c + e * .43 + .1, 24.4, 30.2, 0, .1)
    for z in (24.9, 28.1):                             # stacked slabs at the corners of the bell storey
        for k in range(4):
            for u, v in ((-.28, 2.75), (w.L - 2.75, w.L + .28)):
                w.box(CONCRETE, u, v, z + .52 * k, z + .52 * k + .2, 0, .28)
            w.face(IRON, .3, 2.6, z + .52 * k + .2, z + .52 * k + .4, .02)
            w.face(IRON, w.L - 2.6, w.L - .3, z + .52 * k + .2, z + .52 * k + .4, .02)
    if i in (0, 2):
        window(w, c, .25, 19, 20.6, 1, lintel=False)
hip(T, TILE, box4(x0 - .3, x1 + .3, y0 - .3, y1 + .3), TOP + .15, 34.7, 3.96)
m = P((x0 + x1) / 2, (y0 + y1) / 2)
turning(T, IRON, *m, [(.12, 34.4), (.12, 35.0), (.3, 35.2), (.3, 35.5), (.08, 35.8), (.05, 35.9)], 8)
beam(T, IRON, (*m, 35.7), (*m, 38.0), .09)
beam(T, IRON, (*(V(m) - Y * .55), 37.2), (*(V(m) + Y * .55), 37.2), .09)

w = ws[1]
c = w.L / 2
w.face(DOOR, c - 2.35, c + 2.35, DOORSTEP, 9.4, -.9)
for u, s in ((c - 2.35, 1), (c + 2.35, -1)):
    q = (w.p(u, DOORSTEP), w.p(u, DOORSTEP, -.9), w.p(u, 9.4, -.9), w.p(u, 9.4))
    face(T, BAND, *q[::s])
w.shelf(BAND, c - 2.35, c + 2.35, 9.4, -.9, 0)
w.shelf(CONCRETE, c - 2.35, c + 2.35, DOORSTEP, -.9, 0, up=True)
for u in (c - .8, c + .8):
    w.box(BRICK, u - .24, u + .24, DOORSTEP, 9.4, -.9, -.12)
for k in range(3):
    u = c + (k - 1) * 1.58
    w.box(BRICK, u - .56, u + .56, 6.5, 7.45, -.9, -.6)
    for j in range(6):
        w.face(LIGHT, u - .5 + .17 * j, u - .44 + .17 * j, 6.6, 7.35, -.57)
    w.face(GLASS, u - .54, u + .54, 7.5, 9.3, -.86)
    for z in (8.1, 8.7):
        w.box(BAR, u - .54, u + .54, z - .03, z + .03, -.86, -.8)
    for v in (-.18, .18):
        w.box(BAR, u + v - .03, u + v + .03, 7.5, 9.3, -.86, -.8)
    w.box(BAR, u - .03, u + .03, DOORSTEP, 6.4, -.86, -.8)
    for z in (4.1, 5.2):
        w.box(BAR, u - .54, u + .54, z - .025, z + .025, -.86, -.81)
for k in range(19):                                    # upright bricks over the portal and the flat arch above the rider
    w.face(LIGHT, c - 2.5 + .265 * k, c - 2.33 + .265 * k, 9.45, 10.7, .02)
for k in range(12):
    a0, a1 = (math.pi * (.22 + .56 * (k + e) / 12) for e in (.06, .94))
    p = lambda a, r: w.p(c + r * math.cos(a), 14.1 + r * math.sin(a), .03)
    face(T, LIGHT, p(a0, 3.3), p(a0, 3.75), p(a1, 3.75), p(a1, 3.3))

# Saint George on his horse, resting on two stone blocks (Jakob Wilhelm Fehrle)
s = lambda u, z, o: w.p(c + u, z, o)
for u in (-1.1, 1.1):
    w.box(STONE, c + u - .32, c + u + .32, 10.9, 12.7, 0, .75)
w.box(STONE, c - 1.75, c + 1.75, 12.5, 12.85, 0, .95)
w.box(SHADE, c - 1.75, c + 1.6, 12.85, 15.6, 0, .3)
w.box(SHADE, c - 1.4, c + .75, 15.6, 17.4, 0, .28)
w.box(SHADE, c - .55, c + .75, 17.4, 18.3, 0, .26)
beam(T, STONE, s(-1.05, 14.9, .6), s(1.35, 14.75, .6), 1.2, .75)            # horse
beam(T, STONE, s(-1.0, 14.9, .65), s(-1.0, 16.2, .7), .8, .6)
beam(T, STONE, s(-.85, 16.3, .72), s(-1.55, 15.9, .78), .5, .5)
for u, v in ((-1.2, -1.25), (-.7, -.8), (.95, .8), (1.4, 1.5)):
    beam(T, STONE, s(u, 14.5, .6), s(v, 12.85, .65), .33, .4)
beam(T, STONE, s(1.5, 15, .55), s(1.7, 13.2, .5), .25, .3)
beam(T, STONE, s(.05, 15.1, .65), s(.05, 16.9, .72), .95, .65)              # rider, helmet, halo, sword and dragon
beam(T, STONE, s(.05, 16.8, .72), s(.05, 17.55, .74), .5, .5)
beam(T, STONE, s(.05, 17.5, .62), s(.05, 18.15, .55), .9, .3)
beam(T, STONE, s(-.35, 16.5, .8), s(.15, 16.2, 1.02), .3, .3)
beam(T, STONE, s(.55, 16.5, .8), s(.2, 16.2, 1.02), .3, .3)
beam(T, STONE, s(.2, 16.35, 1.05), s(.35, 13.0, .95), .16, .14)
beam(T, STONE, s(-.1, 15.2, 1.0), s(-.1, 13.9, 1.0), .35, .35)
beam(T, STONE, s(-1.6, 13.05, .75), s(1.65, 13.05, .75), .45, .4)
beam(T, STONE, s(-.3, 13.1, .7), s(.2, 13.9, .7), .7, .5)
for e in (-1, 1):
    for k in range(3):
        w.box(STONE, c + e * 2.75 - .5, c + e * 2.75 + .5, 11.0 + .62 * k, 11.38 + .62 * k, 0, .4)

# ---- flight of steps between brick walls ----------------------------------------------------------------------------------------------
E = 'Church steps'
lo, hi = 17.3, 22.1
for k in range(16):
    x = 9.3 + .36 * k
    z = DOORSTEP - .19 * k
    face(E, CONCRETE, Q(x - .36, lo, z), Q(x, lo, z), Q(x, hi, z), Q(x - .36, hi, z))
    face(E, SHADE, Q(x, lo, z - .19), Q(x, hi, z - .19), Q(x, hi, z), Q(x, lo, z))
face(E, CONCRETE, Q(7.5, lo, DOORSTEP), Q(9, lo, DOORSTEP), Q(9, hi, DOORSTEP), Q(7.5, hi, DOORSTEP))
for y in (lo - .45, hi):
    pts = [(7.62, DOORSTEP + .95), (9.2, DOORSTEP + .95), (15.2, .95), (16.4, .95)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        for yy, m in ((y, 1), (y + .45, -1)):
            q = (Q(xa, yy, DEEP), Q(xb, yy, DEEP), Q(xb, yy, zb), Q(xa, yy, za))
            face(E, BRICK, *q[::m])
        face(E, CONCRETE, Q(xa, y - .06, za + .05), Q(xb, y - .06, zb + .05), Q(xb, y + .51, zb + .05), Q(xa, y + .51, za + .05))
        face(E, CONCRETE, Q(xa, y - .06, za - .12), Q(xb, y - .06, zb - .12), Q(xb, y - .06, zb + .05), Q(xa, y - .06, za + .05))
        face(E, CONCRETE, Q(xb, y + .51, zb - .12), Q(xa, y + .51, za - .12), Q(xa, y + .51, za + .05), Q(xb, y + .51, zb + .05))
    face(E, BRICK, Q(16.4, y, DEEP), Q(16.4, y + .45, DEEP), Q(16.4, y + .45, .95), Q(16.4, y, .95))

# ---- parish hall beside the choir and the priest's house beside the tower ----------------------------------------------------------
H = 'Parish hall'
hall = turned([(-1.0, -22.8), (-1.8, -26.7), (21.3, -28.6), (22.2, -17.7), (2.6, -16.1), (-.5, -15.9)])
for i, w in enumerate(walls(H, hall)):
    w.face(BRICK, 0, w.L, DEEP, 8.4)
    bands(w, .8, 8.2)
    w.box(COPPER, -.5, w.L + .5, 8.3, 8.62, -.2, .5)
    if w.L > 9:
        n = round(w.L / 2.6)
        for k in range(n):
            u = w.L * (k + .5) / n
            window(w, u, .42, 1.6, 4.1, 3, 2, WHITE)
            window(w, u, .72 if k % 2 else .55, 5.6, 7.1, 2, 2, WHITE)
        w.box(BAND, 0, w.L, 4.85, 5.05, 0, .1)
flat(H, COPPER, hall, 8.55)
H = "Priest's house"
house = turned([(7.5, 26.3), (7.2, 23.0), (9.4, 22.8), (9.4, 22.2), (17.5, 21.6), (18.7, 36.6), (8.3, 37.4)])
for w in walls(H, house):
    w.face(BRICK, 0, w.L, DEEP, 8.8)
    bands(w, .8, 8.6, .5)
    w.box(COPPER, -.45, w.L + .45, 8.7, 9.0, -.2, .45)
    if w.L > 7:
        n = round(w.L / 3.2)
        for k in range(n):
            u = w.L * (k + .5) / n
            for z in (3.6, 6.4):
                window(w, u, .8, z, z + 1.45, 1, 2, WHITE)
        w.box(BAND, 0, w.L, 5.6, 5.85, 0, .12)
flat(H, COPPER, house, 8.95)

T0 = 286.0
XS = list(range(-60, 61, 20))
ROWS = [[z - T0 for z in r] for r in (
    (291.9, 289.3, 286.9, 285.3, 284.6, 284.2, 284.1), (292.9, 290.2, 287.8, 286.1, 285.2, 284.8, 284.5),
    (293.2, 290.6, 288.2, 286.6, 285.7, 285.2, 284.9), (292.7, 290.4, 288.3, 286.8, 286.0, 285.6, 285.2),
    (292.0, 290.0, 288.3, 287.0, 286.4, 286.0, 285.6), (291.3, 289.7, 288.2, 287.2, 286.6, 286.3, 285.8),
    (290.8, 289.3, 288.1, 287.3, 286.8, 286.4, 285.9))]
settle(XS, XS, ROWS)
finish('st-georg', '48.79688, 9.18192; x east, y north, z = 0 at 286.0 m above sea level',
       'Outlines and tower height © OpenStreetMap contributors (ODbL); other heights and façades after photographs',
       (('1 From the track', Q(42, -22, 2), Q(2, 4, 12), 24), ('2 Tower portal', Q(33, 14, 4), Q(5, 19.5, 10), 28),
        ('3 Parish hall', Q(45, -45, 12), Q(2, -8, 8), 28), ('4 Entrance side', Q(25, 62, 14), Q(-2, 18, 12), 28),
        ('5 From above', Q(48, -48, 52), Q(-2, 2, 6), 30), ('6 Rear', Q(-52, -40, 22), Q(-6, 2, 8), 28)),
       ground=(.20, .21, .15), sun=(50, 62), relief=(XS, XS, ROWS))
