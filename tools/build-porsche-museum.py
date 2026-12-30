"""Build the Porsche Museum from its OpenStreetMap outline; folds and heights follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, start, turned, walls

start('Porsche Museum')

PANEL = mat('White rhombus panels', (.74, .75, .76), .45, .1)
FOLD = mat('Grey upper fold', (.40, .42, .44), .45, .3)
SEAM = mat('Panel joints', (.43, .45, .47), .7, .1)
MIRROR = mat('Polished steel underside', (.30, .31, .32), .12, .85)
GLASS = mat('Dark museum glass', (.022, .034, .038), .06, .4)
PANE = mat('Lighter glass bays', (.045, .070, .076), .07, .4)
FRAME = mat('Black window frame', (.012, .013, .014), .5, .2)
TRUSS = mat('Trusses behind the glass', (.15, .17, .175), .5, .3)
WHITE = mat('White concrete', (.66, .66, .64), .8)
FLOOR = mat('Striped ramp', (.42, .43, .43), .7)
STRIPE = mat('Ramp glass strips', (.10, .15, .17), .1, .3)
FOYER = mat('Foyer glass', (.10, .16, .17), .08, .3)
ROOF = mat('Roof', (.34, .345, .34), .9)
LETTER = mat('White lettering', (.88, .88, .87), .5)
STAIR = mat('Dark stairs', (.12, .13, .14), .7, .2)
TYRE = mat('Black tyres', (.015, .015, .016), .8)
CARS = [mat(f'Car paint {i}', c, .3, .2) for i, c in enumerate(((.75, .76, .77), (.035, .036, .04), (.42, .44, .46)))]

# OSM way 30698972, © OpenStreetMap contributors (ODbL), metres east/north of 48.8343, 9.1523, with the height
# of the upper and lower edge: glass front A-B towards Porscheplatz, nose C-D towards the bridge, D-G beside the S-Bahn.
SHELL = [((-51.8, -29.6), 19.5, 8.0), ((-42.0, -29.9), 18.0, 7.6), ((25.1, -32.1), 17.0, 9.0), ((73.1, -44.4), 19.0, 9.0),
         ((106.9, -37.1), 27.5, 11.0), ((17.2, 32.9), 25.5, 11.0), ((-24.1, 29.2), 28.5, 11.8)]
mid = V((18, -12))
TOP = [V((*p, t)) for p, t, _ in SHELL]
LOW = []
for p, _, b in SHELL:                                    # every wall leans inwards towards its foot
    d = mid - V(p)
    LOW.append(V((*(V(p) + d.normalized() * 2.6), b)))
N = len(SHELL)

G = 'Museum body'


def outward(m, centre, *pts):
    "face turned away from the middle of a convex part"
    n = (pts[1] - pts[0]).cross(pts[2] - pts[1])
    face(G, m, *(pts if n.dot(sum(pts, V((0, 0, 0))) / len(pts) - centre) > 0 else pts[::-1]))


def quad(m, a, b, c, d):
    "two triangles; the walls are slightly twisted"
    face(G, m, a, b, c)
    face(G, m, a, c, d)


def panelled(a, b, c, d, m=PANEL, size=3.2):
    "wall a-b below, d-c above, with the rhombus joints of the cladding"
    quad(m, a, b, c, d)
    n = (b - a).cross(d - a).normalized() * .05
    diagonal = lambda u, v: (a + (b - a) * u + (c - b) * v if u >= v else a + (c - d) * u + (d - a) * v) + n
    length, height = ((b - a).length + (c - d).length) / 2, ((d - a).length + (c - b).length) / 2
    k = height / length * .6                             # steep joints, as on the building
    count = max(2, round(length * (1 + k) / size))
    for turn in (0, 1):
        for i in range(1, count):
            s = (1 + k) * i / count
            ends = sorted((max(0, (s - 1) / k), min(1, s / k)))
            if ends[1] - ends[0] < .02:
                continue
            pts = []
            for t in range(5):
                v = ends[0] + (ends[1] - ends[0]) * t / 4
                u = min(max(s - k * v, 0), 1)
                pts.append(diagonal(1 - u if turn else u, v))
            for p, q in zip(pts, pts[1:]):
                w = (q - p).cross(n).normalized() * .035
                face(G, SEAM, p - w, p + w, q + w, q - w)


for i in range(N):
    j = (i + 1) % N
    a, b, c, d = LOW[i], LOW[j], TOP[j], TOP[i]
    if i == 5:                                            # glass front
        out = (b - a).cross(d - a).normalized()
        at = lambda u, v, o=0: (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v + out * o
        quad(FRAME, a, b, c, d)
        n = 22
        for k in range(n):
            for v0, v1 in ((.03, .24), (.24, .47), (.53, .75), (.75, .97)):
                u0, u1 = .015 + .97 * k / n, .015 + .97 * (k + 1) / n
                face(G, PANE if (k * 5 + int(v0 * 9)) % 7 < 2 else GLASS, at(u0, v0, .05), at(u1, v0, .05), at(u1, v1, .05), at(u0, v1, .05))
            beam(G, TRUSS, at(.015 + .97 * k / n, .03, .09), at(.015 + .97 * k / n, .97, .09), .07)
        for k in range(8):                                # raking trusses show through the glass
            u = .03 + .94 * k / 8
            for v0, v1 in ((.04, .47), (.53, .96)):
                beam(G, TRUSS, at(u + (.1 if k % 2 else 0), v0, .06), at(u + (0 if k % 2 else .1), v1, .06), .38, .06)
        letters(G, LETTER, 'PORSCHE', 1.75, lambda x, y: at(.71 + x / 41, .87 + y / 15.5, .16), 1.12)
        letters(G, LETTER, 'MUSEUM', 1.35, lambda x, y: at(.885 + x / 41, .867 + y / 15.5, .16), 1.0)
    elif i == 3:                                          # nose with its deep window
        inner = [a.lerp(b, u).lerp(d.lerp(c, u), v) for u, v in ((.2, .24), (.8, .24), (.8, .56), (.2, .52))]
        inner = [p + (mid.to_3d() - p).normalized() * 2.5 for p in inner]
        for k, m in enumerate((PANEL, PANEL, FOLD, PANEL)):
            o = (a, b, c, d)
            n = (k + 1) % 4
            quad(m, o[k], o[n], inner[n], inner[k])
        face(G, GLASS, *inner)
        for t in range(1, 6):
            beam(G, FRAME, inner[0].lerp(inner[1], t / 6), inner[3].lerp(inner[2], t / 6), .18)
    else:
        panelled(a, b, c, d)

# Roof in two folds and the mirrored underside, which is highest above the entrance.
ridge = [V((-6, 6, 26.6)), V((62, -26, 24.2))]
for i, k in ((0, 0), (1, 0), (2, 1), (3, 1), (4, 1), (5, 0), (6, 0)):
    j = (i + 1) % N
    m = 0 if (i + 1) % N in (0, 1, 2, 5, 6) and i != 4 else 1
    face(G, FOLD if i in (2, 3) else ROOF, TOP[i], TOP[j], ridge[k])
face(G, ROOF, TOP[2], ridge[1], ridge[0])
face(G, ROOF, TOP[5], ridge[0], ridge[1])
belly = [V((-14, 0, 9.4)), V((34, -8, 13.0)), V((78, -32, 9.2))]
for i, k in enumerate((0, 0, 1, 2, 1, 0, 0)):
    face(G, MIRROR, LOW[(i + 1) % N], LOW[i], belly[k])
face(G, MIRROR, LOW[2], belly[0], belly[1])
face(G, MIRROR, LOW[3], belly[1], belly[2])
face(G, MIRROR, LOW[4], belly[2], belly[1])
face(G, MIRROR, LOW[5], belly[1], belly[0])

# --- three flared concrete cores and the glazed escalator ------------------------------------------------
G = 'Cores'


def core(x, y, turn, foot, head, top, lean=(0, 0)):
    c, s = math.cos(turn), math.sin(turn)
    ring = lambda w, d, z, dx, dy: [V((x + dx + c * u - s * v, y + dy + s * u + c * v, z)) for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))]
    lo, hi = ring(*foot, -3, 0, 0), ring(*head, top, *lean)
    knee = [p.lerp(q, .35) for p, q in zip(lo, ring(foot[0] * 1.05, foot[1] * 1.05, top, *lean))]
    for r0, r1 in ((lo, knee), (knee, hi)):
        for k in range(4):
            face(G, WHITE, r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k])


core(-33, -15, 1.15, (6.5, 4.0), (11.0, 5.5), 10.6, (1, -1))
core(-6, -18, .1, (5.0, 4.5), (8.5, 7.0), 11.4)
core(64, -27, -.55, (7.5, 4.0), (13.0, 6.0), 11.6, (3, -1))
a, b = V((2, 3, 4.2)), V((31, -9, 13.4))
side, up = V((.38, .92, 0)) * 2.6, V((0, 0, 4.2))
box = [(a - side, a + side, a + side + up, a - side + up), (b - side, b + side, b + side + up, b - side + up)]
for k in range(4):
    n = (k + 1) % 4
    p, q, r, s = box[0][k], box[0][n], box[1][n], box[1][k]
    outward(FOYER, (a + b + up) / 2, p, q, r, s)
    for t in range(6):
        f, g = t / 6, (t + 1) / 6
        beam(G, WHITE, p.lerp(s, f), q.lerp(r, g), .28)
        beam(G, WHITE, q.lerp(r, f), p.lerp(s, g), .28)
outward(FOYER, (a + b + up) / 2, *box[0])

# --- folded entrance level: a ramp that rises from the square over the glazed foyer --------------------------
G = 'Entrance level'
deck = [V(p) for p in ((25, 24, .5), (-14, 15, 4.9), (-33, 4, 4.9), (-40, -22, 4.9), (24, -29, 4.9), (70, -38, 4.9), (92, -33, 3.2), (44, 2, 1.2))]
hub = V((8, -8, 4.9))
for k, p in enumerate(deck):
    q = deck[(k + 1) % len(deck)]
    face(G, FLOOR, p, q, hub)
    face(G, WHITE, p + V((0, 0, -.9)), q + V((0, 0, -.9)), q, p)
    w = Wall(G, p.xy, q.xy)
    w.face(WHITE, -.0, w.L, -4, .15, -.6)
    glazed = k in (0, 1, 2)
    lo, hi = V(w.p(0, .15, -.8)), V(w.p(w.L, .15, -.8))
    face(G, FOYER if glazed else WHITE, lo, hi, V((hi.x, hi.y, max(q.z - .8, .2))), V((lo.x, lo.y, max(p.z - .8, .2))))
    if glazed:
        for t in range(int(w.L / 2.6) + 1):
            f = t / int(w.L / 2.6)
            r = lo.lerp(hi, f)
            beam(G, FRAME, r, (r.x, r.y, max(p.z + (q.z - p.z) * f - .8, .25)), .12)
for k in range(9):                                        # glass strips across the ramp
    p, q = deck[0].lerp(deck[1], .08 + k * .1), hub.lerp(deck[7], .7 - k * .07)
    d = (q - p).cross(V((0, 0, 1))).normalized() * (.35 + .25 * (k % 3))
    lift = V((0, 0, .07))
    face(G, STRIPE, p - d + lift, p + d + lift, q + d + lift, q - d + lift)
for k in range(14):                                       # outside stair at the nose
    x, y = V((100, -41)).lerp(V((86, -36)), k / 13)
    beam(G, STAIR, (x - 1, y - 2.2, .35 * k + .2), (x + 1, y + 2.2, .35 * k + .2), 1.1, .2)
for y in (-2.2, 2.2):
    beam(G, WHITE, (100, -41 + y, -.3), (86, -36 + y, 4.4), .3, .9)
for k in range(8):                                        # seating cubes in front of the café
    x, y = V((-26, 17)).lerp(V((-42, 0)), k / 7)
    beam(G, WHITE, (x, y, 0), (x, y, .5), 1.3)

# --- "Inspiration 911" on Porscheplatz, 24 m ------------------------------------------------------------------
G = 'Sculpture'
c0 = V((-10, 65))
for k, (turn, tall) in enumerate(((.5, 24), (2.6, 22), (4.6, 18.5))):
    d = V((math.cos(turn), math.sin(turn)))
    s = V((-d.y, d.x))
    foot, head = c0 - d * 5.5 + s * 1.2, c0 + d * 6.5 - s * .8
    lo = [V((*(foot + d * i + s * j), 0)) for i, j in ((-1.3, -.8), (1.3, -.8), (1.3, .8), (-1.3, .8))]
    hi = [V((*(head + d * i + s * j), tall)) for i, j in ((-.75, -1.0), (.75, -1.0), (.75, 1.0), (-.75, 1.0))]
    for t in range(4):
        n = (t + 1) % 4
        face(G, PANEL, lo[t], lo[n], hi[n], hi[t])
    axis = (V((*head, tall)) - V((*foot, 0))).normalized()   # the car climbs along the pillar
    left = axis.cross(V((*d, 0))).normalized()
    top_ = left.cross(axis).normalized()
    if top_.z < 0:
        top_, left = -top_, -left
    o = V((*head, tall)) + top_ * .9
    profile = [(-2.2, 0), (2.2, 0), (2.25, .45), (1.35, .72), (.45, 1.28), (-.45, 1.3), (-2.1, .75)]
    pt = lambda x, z, y: o + axis * x + top_ * z + left * y
    for (x0, z0), (x1, z1) in zip(profile, profile[1:] + profile[:1]):
        glassy = z0 > .7 and z1 > .7 and x0 > -.4
        outward(FRAME if glassy else CARS[k], o + top_ * .6, pt(x0, z0, -.9), pt(x1, z1, -.9), pt(x1, z1, .9), pt(x0, z0, .9))
    for y in (-.9, .9):
        outward(CARS[k], o + top_ * .6, *[pt(x, z, y) for x, z in profile])
        for x in (-1.35, 1.4):
            p = pt(x, .05, y)
            beam(G, TYRE, p - left * .13, p + left * .13, .68)

finish('porsche-museum', '48.8343, 9.1523; x east, y north, z = 0 at the entrance',
       'Outline © OpenStreetMap contributors (ODbL); heights and folds estimated from photographs',
       (('1 From Porscheplatz', (-74, 74, 3), (6, -4, 13), 26), ('2 From the air', (48, 128, 52), (12, 0, 10), 32),
        ('3 Nose from the bridge', (150, -72, 9), (78, -34, 14), 32), ('4 S-Bahn side', (-70, -105, 16), (22, -20, 12), 28)))
