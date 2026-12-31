"""Build the Museum am Löwentor (Naturkundemuseum, 1985) from its OpenStreetMap outline; heights and façades follow photographs."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, letters, mat, settle, start, tessellate_polygon, turned, walls

start('Museum am Löwentor')

CONCRETE = mat('Board-marked concrete', (.40, .385, .35), .95)
STREAK = mat('Weathered concrete', (.29, .28, .25), .96)
COPPER = mat('Brown-green copper', (.135, .145, .095), .65, .3)
SEAM = mat('Copper seams', (.088, .096, .064), .7, .3)
ROOF = mat('Dark flat roof', (.10, .10, .095), .96)
SOFFIT = mat('White soffit', (.60, .58, .54), .9)
WALL = mat('Grey stone wall', (.20, .19, .18), .9)
JOINT = mat('Stone joints', (.14, .135, .125), .95)
GLASS = mat('Dark museum glass', (.045, .06, .065), .15, .3)
FRAME = mat('Petrol window frames', (.035, .10, .12), .5, .3)
SIGN = mat('White sign letters', (.75, .74, .70), .6)
YELLOW = mat('Yellow banner', (.62, .58, .10), .8)
BLACK = mat('Black dinosaur print', (.03, .03, .03), .8)
ROCK = mat('Boulders', (.42, .38, .29), .95)

# OSM ways 13865445 and 1310716155, © OpenStreetMap contributors (ODbL), metres around 48.80537, 9.19017; x east, y north.
# The band ends inside the concrete blocks, which stand free in front of it.
EDGE = turned([(-30.0, -23.0), (-25.0, -26.4), (-8.0, -41.5), (-.9, -39.4), (16.8, -40.0), (19.3, -33.7), (24.9, -27.3), (31.4, -19.8), (29.5, -15.8), (27.6, 9.6),
               (14.8, 8.4), (13.8, 5.4), (-1.8, 18.6), (-2.4, 26.1), (3.3, 38.2), (-7.7, 47.6), (-31.4, 20.3), (-29.0, -14.7)])
BELOW = turned([(-29.6, -23.0), (-25.0, -26.0), (-8.0, -41.0), (-.9, -39.4), (.3, -37.9), (-.3, -35.8), (3.4, -34.3), (7.2, -32.9), (7.8, -34.6), (14.9, -34.1), (14.8, -31.4),
                (17.8, -31.1), (22.6, -25.4), (24.9, -26.9), (31.0, -19.8), (29.0, -15.8), (27.1, 9.1), (15.2, 7.9), (14.0, 4.8), (-2.3, 18.4), (-2.9, 26.1),
                (2.8, 38.1), (-7.7, 47.0), (-30.8, 20.1), (-28.4, -14.7)])
DEEP, UNDER = -4, 4.5
PEAK = {(16.8, -40.0): 9.9, (-.9, -39.4): 8.6, (19.3, -33.7): 9.2, (24.9, -27.3): 8.3, (13.8, 5.4): 8.4}
top = lambda p: PEAK.get(tuple(p), 7.8)


def inset(poly, d):
    n, out = len(poly), []
    lines = [Wall('', poly[i], poly[(i + 1) % n]) for i in range(n)]
    for i in range(n):
        a, b = lines[i - 1], lines[i]
        p, q = a.a - a.n * d, b.a - b.n * d
        c = a.d.x * b.d.y - a.d.y * b.d.x
        out.append(tuple(q) if abs(c) < .05 else tuple(p + a.d * (((q - p).x * b.d.y - (q - p).y * b.d.x) / c)))
    return out


def sheet(g, m, pts, up=True):
    "surface over an outline whose corners lie at different heights"
    for t in tessellate_polygon([[V((p[0], p[1], 0)) for p in pts]]):
        a, b, c = (V(pts[i][:2]) for i in t)
        t = t if ((b - a).cross(c - a) > 0) == up else t[::-1]
        face(g, m, *[pts[i] for i in t])


def panes(w, u0, u1, z0, z1, wide=1.35, high=1.1, o=.02):
    "glass wall with a square grid of bars"
    w.face(GLASS, u0, u1, z0, z1, o)
    n, k = max(1, round((u1 - u0) / wide)), max(1, round((z1 - z0) / high))
    for j in range(n + 1):
        u = u0 + (u1 - u0) * j / n
        w.box(FRAME, u - .045, u + .045, z0, z1, o, o + .12)
    for j in range(k + 1):
        z = z0 + (z1 - z0) * j / k
        w.box(FRAME, u0, u1, z - .04, z + .04, o, o + .1)


def boards(g, a, b, c, d, n):
    "upright board marks and rain streaks on a sloping concrete face"
    a, b, c, d = (V(p) for p in (a, b, c, d))
    lift = (b - a).cross(d - a).normalized() * .02
    for k in range(1, n):
        t = k / n
        p, q = a.lerp(b, t) + lift, d.lerp(c, t) + lift
        s = (b - a).normalized() * (.05 if k % 3 else .16)
        face(g, STREAK, p - s, p + s, q + s * .6, q - s * .6)


def bastion(g, base, crown):
    "battered concrete block: the sides lean inwards to a slanting top"
    n = len(base)
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = (*base[i], DEEP), (*base[j], DEEP), crown[j], crown[i]
        k = max(2, round((V(b) - V(a)).length / 1.1))
        foot, head = ([V(p).lerp(V(q), t / k) for t in range(k + 1)] for p, q in ((a, b), (d, c)))
        for t in range(k):                             # strips, as the long sides are slightly twisted
            face(g, CONCRETE, foot[t], foot[t + 1], head[t + 1], head[t])
        boards(g, a, b, c, d, k)
        beam(g, STREAK, d, c, .3, .16)
    sheet(g, STREAK, crown)


# ---- walls below the copper band ----------------------------------------------------------------------------------------------------------------
G = 'Ground floor'
for w in walls(G, BELOW):
    mid = V(w.p(w.L / 2, 0)[:2])
    entrance = mid.y < -24 and mid.x > -1
    court = -3.5 < mid.x < 16 and 4 < mid.y < 34
    if entrance and w.L > 6.5 and w.n.y < -.95:           # stone wall with the museum's name
        w.face(WALL, 0, w.L, DEEP, UNDER)
        for k in range(1, 6):
            w.face(JOINT, 0, w.L, .75 * k - .015, .75 * k + .015, .012)
            for j in range(7):
                u = w.L * (j + (.5 if k % 2 else 0)) / 7
                if u:
                    w.face(JOINT, u - .015, u + .015, .75 * (k - 1), .75 * k, .012)
        letters(G, SIGN, 'museum am löwentor', .55, lambda x, y: w.p(w.L * .56 + x, 2.95 + y, .06))
        w.box(YELLOW, -.9, .75, .5, 4.3, .05, .12)
        beam(G, BLACK, w.p(-.6, 2.5, .15), w.p(.5, 3.1, .15), .75, .04)
        beam(G, BLACK, w.p(-.5, 2.0, .15), w.p(.4, 2.1, .15), .3, .04)
        beam(G, BLACK, w.p(.2, 1.0, .15), w.p(.5, 2.6, .15), .5, .04)
    elif entrance or court:
        w.face(CONCRETE, 0, w.L, DEEP, .15)
        w.face(WALL, 0, w.L, .1, UNDER)
        if w.L > .9:
            panes(w, .1, w.L - .1, .15, UNDER)
    else:
        w.face(CONCRETE, 0, w.L, DEEP, UNDER)
        for k in range(1, int(w.L / 1.2)):
            u = w.L * k / int(w.L / 1.2)
            w.face(STREAK, u - .03, u + .03, 0, UNDER, .012)
        if w.L > 12:                                   # long window strips towards the tracks and the park
            panes(w, w.L * .12, w.L * .42, 1.5, 3.9)
            panes(w, w.L * .56, w.L * .88, 1.5, 3.9)

# ---- copper band and roof -------------------------------------------------------------------------------------------------------------------------------
B = 'Copper band'
lo, hi = inset(EDGE, -.35), inset(EDGE, 1.1)
high = [top(p) for p in EDGE]
sheet(B, SOFFIT, [(*p, UNDER) for p in lo], False)
n = len(EDGE)
for i in range(n):
    j = (i + 1) % n
    a, b, c, d = (V(p) for p in ((*lo[i], UNDER), (*lo[j], UNDER), (*hi[j], high[j]), (*hi[i], high[i])))
    face(B, COPPER, a, b, c, d)
    lift = (b - a).cross(d - a).normalized() * .035
    k = max(2, round((b - a).length / .75))
    for q in range(k + 1):
        beam(B, SEAM, a.lerp(b, q / k) + lift, d.lerp(c, q / k) + lift, .06, .07)
    beam(B, SEAM, d, c, .28, .14)
    beam(B, SEAM, a + V((0, 0, .08)), b + V((0, 0, .08)), .12, .16)
sheet(B, ROOF, [(*p, z - .04) for p, z in zip(hi, high)])
for (x, y), size, h in (((6, -20), (12, 9), 10.2), ((-14, -2), (13, 10), 10.0), ((-15, 24), (9, 9), 9.8), ((17, -7), (8, 9), 9.7)):   # roof lights over the exhibition
    p, q = [(x - size[0] / 2, y - size[1] / 2), (x + size[0] / 2, y - size[1] / 2), (x + size[0] / 2, y + size[1] / 2), (x - size[0] / 2, y + size[1] / 2)], []
    q = [(*(V(c) + (V((x, y)) - V(c)) * .3), h) for c in p]
    for i in range(4):
        j = (i + 1) % 4
        a, b, c, d = (*p[i], 7.6), (*p[j], 7.6), q[j], q[i]
        face('Roof lights', COPPER, a, b, c, d)
        for k in range(1, 9):
            beam('Roof lights', SEAM, V(a).lerp(V(b), k / 9) + V((0, 0, .04)), V(d).lerp(V(c), k / 9) + V((0, 0, .04)), .06, .06)
    sheet('Roof lights', GLASS, q)
    for i in range(4):
        beam('Roof lights', FRAME, q[i], q[(i + 1) % 4], .16, .12)

# ---- battered concrete blocks at the corners --------------------------------------------------------------------------------------------------------------
K = 'Concrete blocks'
bastion(K, [(-31.2, -30.7), (-9.3, -49.3), (-1.4, -40.2), (-22.5, -20.5)],
        [(-27.6, -28.6, 9.0), (-9.6, -43.8, 12.6), (-6.4, -39.6, 11.4), (-22.8, -24.6, 8.6)])
bastion(K, [(-32.6, 4.0), (-24.0, 4.0), (-24.0, 22.0), (-32.4, 21.2)], [(-31.0, 5.6, 8.8), (-25.6, 6.4, 8.8), (-25.6, 18.6, 11.2), (-31.0, 19.4, 11.2)])
bastion(K, [(-17.8, 38.9), (-9.0, 31.5), (4.7, 39.3), (-7.8, 49.6)], [(-16.2, 38.6, 9.0), (-8.6, 33.8, 8.8), (3.0, 39.0, 11.0), (-7.7, 47.8, 11.6)])
bastion(K, [(24.0, 1.5), (30.8, 2.0), (30.2, 11.8), (22.3, 11.4)], [(25.0, 3.4, 8.8), (29.7, 3.4, 9.2), (29.0, 10.6, 10.4), (23.6, 10.3, 10.0)])
for x, y, s in ((1.5, -43.2, .7), (-1.0, -45.0, .9), (-3.5, -47.8, 1.0), (-6.2, -50.6, .8), (13.6, -37.2, 1.4), (14.9, -36.5, .9)):
    beam('Boulders', ROCK, (x - s * .8, y, -.6), (x + s * .8, y + s * .3, s * .55), s * .9, s * .8)

# The museum lies in a hollow about 4 m below the U12. The app draws its ground there at track height, which would bury
# the entrance, so the model stands on level ground at that height.
XS, ROWS = (-60, 60), ((0, 0), (0, 0))
settle(XS, XS, ROWS)
finish('museum-loewentor', '48.80537, 9.19017; x east, y north, z = 0 at 270.9 m above sea level, the ground beside the U12',
       'Outline © OpenStreetMap contributors (ODbL); heights and façades after photographs',
       (('1 From the track', (-57, -50, 6), (-8, -8, 5), 22), ('2 Entrance', (34, -72, 1.6), (8, -34, 5), 26),
        ('3 Entrance wall', (12, -62, 1.8), (9, -34, 4.5), 26), ('4 Pond side', (40, 52, 6), (0, 14, 5), 26),
        ('5 From above', (55, -75, 58), (-1, -2, 3), 30), ('6 Track side', (-72, 30, 12), (-14, 2, 5), 26)),
       ground=(.22, .24, .15), sun=(50, 30), relief=(XS, XS, ROWS))
