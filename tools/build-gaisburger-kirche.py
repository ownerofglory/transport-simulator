"""Build the Gaisburger Kirche (Martin Elsaesser, 1913) from its OpenStreetMap outline; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, hip, mat, outward, settle, start, turned, turning, walls

start('Gaisburger Kirche')

RENDER = mat('Pale render', (.64, .63, .59), .9)
PANEL = mat('Lighter pilasters', (.72, .71, .67), .88)
STONE = mat('Grey cast stone', (.33, .315, .285), .92)
PLINTH = mat('Rough grey plinth', (.23, .22, .20), .95)
SLATE = mat('Slate roofs', (.075, .08, .09), .75, .1)
COURSE = mat('Slate courses', (.05, .054, .062), .8)
GUTTER = mat('Copper gutters', (.15, .06, .04), .6, .3)
CAP = mat('Grey metal cap', (.42, .43, .42), .5, .4)
GLASS = mat('Leaded windows', (.05, .065, .08), .15, .3)
BAR = mat('Cream window bars', (.60, .57, .46), .7)
WOOD = mat('Oak doors', (.27, .10, .035), .7)
LOUVRE = mat('Sound louvres', (.03, .03, .032), .9)
GOLD = mat('Gilding', (.62, .42, .10), .35, .7)
DIAL = mat('Dark clock ring', (.10, .10, .10), .6)

# OSM way 241569843 and its building parts, © OpenStreetMap contributors (ODbL), metres around 48.78603, 9.218,
# turned onto the church's own axes: x from the entrance to the apse, y from the track side to the north-west side.
O, X = V((-4.8, -20.2)), V((.649, .761))
Y = V((-X.y, X.x))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
box4 = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]    # sides: track, apse, north-west, front
MID, EAVE, DEEP = 11.3, 10.6, -8


def rounded(half, z0, spring, n=12):
    return [(-half, z0), (half, z0)] + [(half * math.cos(math.pi * k / n), spring + half * math.sin(math.pi * k / n)) for k in range(n + 1)]


def oval(w, u, z, a, b, o, m, n=16):
    face(w.g, m, *[w.p(u + a * math.cos(2 * math.pi * k / n), z + b * math.sin(2 * math.pi * k / n), o) for k in range(n)])


def roundel(w, u, z, r):
    "round window with spokes and a stone ring"
    oval(w, u, z, r + .3, r + .3, .05, STONE, 20)
    oval(w, u, z, r, r, .08, GLASS, 20)
    for k in range(4):
        a = math.pi * k / 4
        beam(w.g, BAR, w.p(u - r * math.cos(a), z - r * math.sin(a), .1), w.p(u + r * math.cos(a), z + r * math.sin(a), .1), .06, .04)
    ring = [w.p(u + r * .5 * math.cos(math.pi * k / 4), z + r * .5 * math.sin(math.pi * k / 4), .11) for k in range(8)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        beam(w.g, BAR, a, b, .06, .04)


def arched(w, u, half, z0, spring, fill=GLASS, trim=.3, cols=3, step=.9, o=0):
    face(w.g, STONE, *[w.p(u + x, z, o + .06) for x, z in rounded(half + trim, z0 - trim * .6, spring)])
    face(w.g, fill, *[w.p(u + x, z, o + .1) for x, z in rounded(half, z0, spring)])
    w.box(STONE, u - .22, u + .22, spring + half - .15, spring + half + .55, 0, o + .2)
    if fill is GLASS:
        for k in range(1, cols):
            x = -half + 2 * half * k / cols
            w.box(BAR, u + x - .045, u + x + .045, z0, spring + math.sqrt(half * half - x * x) - .05, .1, .15)
        for k in range(1, int((spring - z0) / step) + 1):
            w.box(BAR, u - half, u + half, z0 + step * k - .035, z0 + step * k + .035, .1, .14)
    elif fill is LOUVRE:
        for k in range(int((spring + half * .6 - z0) / .45)):
            w.box(STONE, u - half * .95, u + half * .95, z0 + .45 * k, z0 + .45 * k + .07, .1, .13)


def door(w, u, half, spring):
    arched(w, u, half, .25, spring, WOOD, .4, o=.2)    # stands in front of the plinth
    face(w.g, GLASS, *[w.p(u + x, z, .33) for x, z in rounded(half * .92, spring, spring)[2:]])
    w.box(STONE, u - .05, u + .05, .3, spring, .3, .36)
    for s in (-1, 1):
        c = u + s * half / 2
        face(w.g, STONE, w.p(c - .22, 1.6, .33), w.p(c, 1.25, .33), w.p(c + .22, 1.6, .33), w.p(c, 1.95, .33))
    for k in range(3):
        w.box(PLINTH, u - half - .9 - .35 * k, u + half + .9 + .35 * k, -3, .2 - .17 * k, 0, .8 + .4 * k)


def pilaster(w, u, half, z0, z1, d=.22, flutes=0):
    w.box(PANEL, u - half, u + half, z0, z1, 0, d)
    w.box(STONE, u - half - .08, u + half + .08, z1 - .35, z1, 0, d + .1)
    w.box(STONE, u - half - .06, u + half + .06, z0, z0 + .4, 0, d + .06)
    for k in range(flutes):
        x = u - half + 2 * half * (k + .5) / flutes
        w.face(STONE, x - .03, x + .03, z0 + .5, z1 - .5, d + .012)


def body(g, poly, top, eave=.75, skip=()):
    ws = walls(g, poly)
    for i, w in enumerate(ws):
        w.face(RENDER, 0, w.L, DEEP, top)
        if i in skip:
            continue
        w.box(PLINTH, 0, w.L, DEEP, 1.25, 0, .18)
        w.box(STONE, 0, w.L, 1.25, 1.4, 0, .26)
        w.box(STONE, 0, w.L, top - .95, top - .8, 0, .16)
        w.box(STONE, -.1, w.L + .1, top - .3, top, 0, eave * .6)
        w.box(GUTTER, -.2, w.L + .2, top, top + .16, 0, eave + .1)
    return ws


# ---- body: entrance part, wider nave and the shoulder before the apse -------------------------------------------------------------------
B = 'Church body'
front = body(B, box4(0, 15, 0, 22.6), EAVE, skip=(1,))
nave = body(B, box4(14.9, 27.5, -1.05, 23.5), EAVE)
back = body(B, box4(27.4, 32, .45, 22.6), EAVE, skip=(3,))
track, west = nave[0], nave[2]
for w in (track, west):
    at = (lambda x: x - 14.9) if w is track else (lambda x: 27.5 - x)
    for x in (16.2, 19.85, 23.35, 26.95):
        pilaster(w, at(x) if .5 < at(x) < w.L - .5 else min(max(at(x), .55), w.L - .55), .5, 1.4, EAVE - .95)
    for x in (18.0, 21.6, 25.15):
        arched(w, at(x), .95, 3.3, 7.4)
for w in (front[0], front[2]):
    at = (lambda x: x) if w is front[0] else (lambda x: 15 - x)
    for x in (.6, 5.55, 9.75, 13.9):
        pilaster(w, min(max(at(x), .55), w.L - .55), .45, 1.4, EAVE - .95)
    door(w, at(7.65), 1.0, 2.6)
    w.box(STONE, at(7.65) - .45, at(7.65) + .45, 4.6, 6.1, 0, .18)
    roundel(w, at(7.65), 7.8, .7)
    for x in (3.1, 11.8):
        oval(w, at(x), 2.6, .42, .65, .05, STONE)
        oval(w, at(x), 2.6, .3, .5, .08, GLASS)
        arched(w, at(x), .55, 5.2, 7.2, cols=2)
for i in (0, 2):
    arched(back[i], back[i].L / 2, .7, 3.3, 7.0, cols=2)

# ---- entrance front: three arches between fluted pilasters ----------------------------------------------------------------------------------
F = 'Entrance front'
ws = body(F, box4(-1.1, 4, 5.4, 17.7), EAVE + .1, skip=(1,))
w = ws[3]
c = w.L / 2
for k in range(4):
    pilaster(w, c + (k - 1.5) * 3.55, .55, 1.4, EAVE - .85, .3, 6)
for k in range(3):
    u = c + (k - 1) * 3.55
    if k == 1:
        door(w, u, 1.0, 2.7)
    else:
        arched(w, u, 1.0, 1.7, 2.9, step=.55, cols=4)
    w.box(BAR, u - 1.1, u + 1.1, 6.9, 8.8, 0, .1)
    w.face(GLASS, u - 1.02, u + 1.02, 6.98, 8.72, .12)
    for j in range(1, 5):
        w.box(BAR, u - 1.02 + .408 * j - .035, u - 1.02 + .408 * j + .035, 6.98, 8.72, .12, .16)
    for z in (7.55, 8.15):
        w.box(BAR, u - 1.02, u + 1.02, z - .03, z + .03, .12, .16)
    w.box(STONE, u - 1.3, u + 1.3, 6.55, 6.75, 0, .25)
    p = lambda x, z, o: w.p(u + x, z, o)             # seated prophets on brackets above the arches
    beam(F, STONE, p(0, 3.9, .3), p(0, 4.65, .42), .6, .45)
    beam(F, STONE, p(0, 4.65, .4), p(0, 5.15, .5), .75, .7)
    beam(F, STONE, p(0, 5.1, .35), p(0, 5.95, .3), .6, .4)
    beam(F, STONE, p(0, 5.95, .32), p(0, 6.4, .32), .3, .3)
for u in (2.6, 20.0):                                 # round windows left and right of the entrance part
    roundel(front[3], u, 7.4, .72)

outward(F, SLATE, Q(2, MID, 5), Q(-1.7, 4.8, EAVE + .26), Q(-1.7, 18.3, EAVE + .26), Q(2.2, 18.3, EAVE + 2.2), Q(2.2, 4.8, EAVE + 2.2))

# ---- roofs ------------------------------------------------------------------------------------------------------------------------------------------
Rf = 'Roofs'
RIDGE = 21.0
z = EAVE + .14
core = Q(17, MID, 5)
a, b, c0, d = Q(-.8, -1.9, z), Q(32.6, -1.9, z), Q(32.6, 24.4, z), Q(-.8, 24.4, z)
r0, r1 = Q(13.5, MID, RIDGE), Q(23.5, MID, RIDGE)
for f in ((a, b, r1, r0), (c0, d, r0, r1), (b, c0, r1), (d, a, r0)):
    outward(Rf, SLATE, core, *f)
    lo, hi = (V(f[0]), V(f[1])), (V(f[-1]), V(f[2]))
    for k in range(1, 12):
        beam(Rf, COURSE, lo[0].lerp(hi[0], k / 12) + V((0, 0, .03)), lo[1].lerp(hi[1], k / 12) + V((0, 0, .03)), .06, .05)
face(Rf, STONE, *[Q(x, y, z - .02) for x, y in ((-.8, 24.4), (32.6, 24.4), (32.6, -1.9), (-.8, -1.9))])
beam(Rf, COURSE, r0, r1, .3, .22)
for x in (9.5, 18.5, 23.5):                           # small dormers above the eaves
    for s in (-1, 1):
        y = MID + s * 9.6
        rise = RIDGE - z
        level = z + rise * (13.15 - 9.6) / 13.15
        e = Wall(Rf, *((P(x - .7, y), P(x + .7, y)) if s < 0 else (P(x + .7, y), P(x - .7, y))))
        e.box(RENDER, 0, 1.4, level - .3, level + 1.0, -1.4, 0)
        e.face(GLASS, .35, 1.05, level + .1, level + .8, .03)
        for u in (-.15, 1.55):
            q = [e.p(u, level + .95, .2), e.p(.7, level + 1.6, .2), e.p(.7, level + 1.6, -2.2), e.p(u, level + .95, -1.6)]
            outward(Rf, SLATE, e.p(.7, level, -1), *q)
        face(Rf, RENDER, e.p(0, level + 1), e.p(1.4, level + 1), e.p(.7, level + 1.55))

# ---- apse: wide round storey, set-back drum with oval windows and a round roof -----------------------------------------------------------------------
S = 'Apse'
cx, n = 28.4, 26
ang = lambda k: -math.pi / 2 - .12 + (math.pi + .24) * k / n
ring = lambda r: [P(cx + r * math.cos(ang(k)), MID + r * math.sin(ang(k))) for k in range(n + 1)]
shell = lambda m, prof: grid(S, m, [[(*p, h) for p in ring(r)] for r, h in prof], False)
R1, R2 = 7.9, 7.0
shell(PLINTH, [(R1 + .25, DEEP), (R1 + .25, 1.25), (R1, 1.4)])
shell(RENDER, [(R1, 1.3), (R1, 9.5)])
shell(STONE, [(R1, 9.0), (R1 + .35, 9.25), (R1 + .8, 9.6), (R1 + .8, 9.8)])
shell(SLATE, [(R1 + .8, 9.8), (R2, 10.6)])
shell(RENDER, [(R2, 10.4), (R2, 13.2)])
shell(STONE, [(R2, 13.0), (R2 + .7, 13.35)])
shell(GUTTER, [(R2 + .7, 13.35), (R2 + .75, 13.55)])
tip = V((*P(22.6, MID), RIDGE + .1))
edge = [V((*p, 13.55)) for p in ring(R2 + .75)]
grid(S, SLATE, [[tuple(p.lerp(tip, t) + V((0, 0, -.6 * math.sin(math.pi * t)))) for p in edge] for t in (0, .25, .5, .75, 1)], False)
for t in (.12, .24, .36, .48, .6, .72):
    pts = [p.lerp(tip, t) + V((0, 0, -.6 * math.sin(math.pi * t) + .04)) for p in edge[::2]]
    for p, q in zip(pts, pts[1:]):
        beam(S, COURSE, p, q, .06, .05)
for i in range(7):                                      # tall windows between pilasters, ovals above them
    t = -math.pi / 2 + math.pi * (i + .5) / 7
    def plane(r, half):
        m, v = V((cx + r * math.cos(t), MID + r * math.sin(t))), V((-math.sin(t), math.cos(t))) * half
        return Wall(S, P(*(m - v)), P(*(m + v)))
    e = plane(R1 - .02, .75)
    e.box(STONE, -.25, 1.75, 3.3, 7.6, -.3, .1)
    e.face(GLASS, 0, 1.5, 3.55, 7.35, .12)
    for u in (.5, 1.0):
        e.box(BAR, u - .04, u + .04, 3.55, 7.35, .12, .16)
    for h in (4.5, 5.45, 6.4):
        e.box(BAR, 0, 1.5, h - .03, h + .03, .12, .16)
    e.face(GLASS, .1, 1.4, -2.6, -.6, .32)
    e = plane(R2 - .02, .8)
    oval(e, .8, 12.0, .8, .58, .08, STONE)
    oval(e, .8, 12.0, .58, .38, .11, GLASS)
    if i < 6:
        t += math.pi / 14
        e = plane(R1 - .04, .4)
        e.box(PANEL, 0, .8, 1.4, 9.1, -.2, .22)
        e.box(STONE, -.08, .88, 8.7, 9.1, -.2, .3)
for t in (-.95, -.3, .3, .95):                          # dormers in the round roof
    m = V(P(cx - 1.0 + 6.2 * math.cos(t), MID + 6.2 * math.sin(t)))
    out = (m - V(P(cx - 1.0, MID))).normalized()
    v = V((-out.y, out.x)) * .7
    e = Wall(S, m - v, m + v)
    e.box(RENDER, 0, 1.4, 13.6, 15.1, -1.6, 0)
    e.face(GLASS, .35, 1.05, 14.15, 14.85, .03)
    for u in (-.15, 1.55):
        outward(S, SLATE, e.p(.7, 14, -1), e.p(u, 15.05, .2), e.p(.7, 15.75, .2), e.p(.7, 15.75, -2.4), e.p(u, 15.05, -2.0))
    face(S, RENDER, e.p(0, 15.1), e.p(1.4, 15.1), e.p(.7, 15.7))

# ---- low vestry on the track side -----------------------------------------------------------------------------------------------------------------------
L = 'Vestry'
ves = turned([P(31.3, -4.2), P(33.5, -5.4), P(36.6, -5.4), P(37.8, -4.2), P(37.6, 5.3), P(36, 6.5), P(33.4, 6.2), P(31.9, 5)])
for w in walls(L, ves):
    w.face(RENDER, 0, w.L, DEEP, 4.2)
    w.box(PLINTH, 0, w.L, DEEP, .5, 0, .15)
    w.box(GUTTER, -.1, w.L + .1, 4.1, 4.3, 0, .6)
    if w.L > 4:
        for k in range(3):
            u = w.L * (k + .5) / 3
            arched(w, u, .42, 1.4, 2.9, cols=2, trim=.18)
            w.face(GLASS, u - .5, u + .5, -2.4, -1.2, .17)
        for k in (0, 1, 2, 3):
            u = min(max(w.L * k / 3, .3), w.L - .3)
            w.box(PANEL, u - .25, u + .25, .5, 4.1, 0, .12)
top = V((*P(34.6, .6), 7.6))
mid = P(34.6, .6)
ext = [V(mid) + (V(p) - V(mid)) * 1.12 for p in ves]
for p, q in zip(ext, ext[1:] + ext[:1]):
    outward(L, SLATE, (*mid, 3), (*p, 4.3), (*q, 4.3), top)

# ---- tower ------------------------------------------------------------------------------------------------------------------------------------------------------
T = 'Tower'
tx, ty = 3.6, MID
sq = lambda h: box4(tx - h, tx + h, ty - h, ty + h)
# broad storey with the small gable and side balustrades
for i, w in enumerate(walls(T, box4(-.4, 9, 6.6, 16.0))):
    w.face(RENDER, 0, w.L, EAVE, 15.0)
    w.box(STONE, -.15, w.L + .15, 14.75, 15.1, 0, .35)
    w.box(STONE, 0, w.L, 15.1, 15.25, -.3, .1)
    for k in range(int(w.L / .42)):
        w.box(STONE, .1 + .42 * k, .3 + .42 * k, 15.25, 15.95, -.2, 0)
    w.box(STONE, 0, w.L, 15.95, 16.12, -.3, .1)
    if i == 3:
        c = w.L / 2
        roundel(w, c, 12.4, .62)
        w.box(STONE, c - .4, c + .4, 13.3, 13.9, 0, .2)
        for s in (-1, 1):
            beam(T, STONE, w.p(c + s * 4.4, 12.3, .35), w.p(c, 14.55, .35), .7, .22)
            for k in range(3):
                q = w.p(c + s * (1.2 + 1.3 * k), 14.1 - .66 * k, .35)
                beam(T, STONE, q, (q[0], q[1], q[2] - .4), .3, .4)
flat(T, STONE, box4(-.4, 9, 6.6, 16.0), 15.12)
W = walls(T, sq(3.6))
for i, w in enumerate(W):
    c = w.L / 2
    w.face(RENDER, 0, w.L, 15, 25.6)
    for u in (.55, w.L - .55):
        w.box(PANEL, u - .55, u + .55, 15, 24.6, 0, .2)
        w.box(STONE, u - .62, u + .62, 24.2, 24.6, 0, .3)
    for d in (-.45, .45):
        w.box(BAR, c + d - .34, c + d + .34, 16.4, 17.8, 0, .08)
        w.face(GLASS, c + d - .27, c + d + .27, 16.47, 17.73, .1)
        w.box(BAR, c + d - .27, c + d + .27, 17.05, 17.11, .1, .14)
    arched(w, c, 1.0, 19.0, 22.6, LOUVRE, .35)
    w.box(STONE, c - 1.5, c + 1.5, 18.4, 18.62, 0, .25)
    w.box(STONE, -.35, w.L + .35, 25.2, 25.6, 0, .4)
    w.box(PANEL, -.2, w.L + .2, 25.6, 25.8, 0, .2)
for w in walls(T, sq(3.55)):                            # clock storey
    c = w.L / 2
    w.face(RENDER, 0, w.L, 25.6, 30.2)
    oval(w, c, 27.9, 1.65, 1.65, .05, STONE, 28)
    oval(w, c, 27.9, 1.5, 1.5, .08, DIAL, 28)
    oval(w, c, 27.9, .95, .95, .1, RENDER, 24)
    for k in range(12):
        a = math.pi * k / 6
        beam(T, GOLD, w.p(c + 1.05 * math.cos(a), 27.9 + 1.05 * math.sin(a), .12), w.p(c + 1.4 * math.cos(a), 27.9 + 1.4 * math.sin(a), .12), .3 if k % 3 == 0 else .12, .05)
    beam(T, GOLD, w.p(c, 27.9, .16), w.p(c + .2, 29.1, .16), .12, .04)
    beam(T, GOLD, w.p(c, 27.9, .15), w.p(c - .75, 28.1, .15), .15, .04)
    w.box(STONE, -.5, w.L + .5, 30.0, 30.5, -.1, .5)
    for u0, u1 in ((-.45, 2.0), (w.L - 2.0, w.L + .45)):  # solid corners of the parapet, railing between them
        w.box(STONE, u0, u1, 30.5, 31.4, .1, .45)
    for z0 in (30.9, 31.3):
        w.box(DIAL, 2.0, w.L - 2.0, z0, z0 + .06, .25, .3)
    for k in range(9):
        u = 2.0 + (w.L - 4) * k / 8
        w.box(DIAL, u - .025, u + .025, 30.5, 31.35, .25, .3)
flat(T, STONE, sq(3.9), 30.52)
for w in walls(T, sq(2.75)):                            # top storey with half-round openings
    c = w.L / 2
    w.face(RENDER, 0, w.L, 30.5, 33.6)
    arched(w, c, .8, 30.7, 32.0, LOUVRE, .25)
    for u in (.35, w.L - .35):
        w.box(PANEL, u - .35, u + .35, 30.5, 33.3, 0, .14)
    w.box(STONE, -.6, w.L + .6, 33.35, 33.6, 0, .6)
    w.box(GUTTER, -.8, w.L + .8, 33.6, 33.75, 0, .8)
prof = [(3.55, 33.75), (2.3, 34.5), (1.45, 35.3), (1.1, 36.0)]     # curved roof and the ribbed metal cap
for (h0, z0), (h1, z1) in zip(prof, prof[1:]):
    p, q = sq(h0), sq(h1)
    for i in range(4):
        j = (i + 1) % 4
        outward(T, SLATE, Q(tx, ty, z0 - 4), (*p[i], z0), (*p[j], z0), (*q[j], z1), (*q[i], z1))
m = P(tx, ty)
turning(T, CAP, *m, [(1.6, 35.4), (1.4, 36.1), (1.12, 37), (1.0, 39.4), (1.25, 39.6), (1.25, 39.9), (.95, 40.0), (.9, 40.7), (.6, 41.0), (0, 41.2)], 8, False)
for k in range(8):
    a = math.pi * k / 4 + math.pi / 8
    d = V((math.cos(a), math.sin(a)))
    beam(T, CAP, (*(V(m) + d * 1.36), 35.7), (*(V(m) + d * 1.0), 39.5), .22, .22)
    beam(T, CAP, (*(V(m) + d * .95), 39.9), (*(V(m) + d * .85), 40.8), .2, .2)

T0 = 235.2
XS = list(range(-60, 61, 20))
ROWS = [[z - T0 for z in r] for r in (
    (238.4, 239.4, 240.1, 240.7, 240.9, 239.4, 236.0), (236.0, 237.0, 237.8, 238.6, 239.1, 238.0, 234.9),
    (234.2, 234.9, 235.6, 236.4, 237.0, 236.2, 233.5), (232.8, 232.9, 233.3, 234.0, 234.6, 234.0, 231.9),
    (231.4, 230.9, 230.8, 231.3, 231.8, 231.4, 230.0), (230.2, 229.2, 228.8, 229.0, 229.4, 229.2, 228.5),
    (229.3, 227.9, 227.1, 227.2, 227.5, 227.5, 227.4))]
settle(XS, XS, ROWS)
finish('gaisburger-kirche', '48.78603, 9.218; x east, y north, z = 0 at 235.2 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); heights and façades after photographs',
       (('1 From the track', (62, 28, 2), (2, 2, 12), 28), ('2 Entrance front', Q(-34, 20, 8), Q(2, 11, 17), 22),
        ('3 Apse', Q(75, 8, 6), Q(22, 11, 12), 28), ('4 Track side', Q(14, -48, 8), Q(16, 8, 13), 26),
        ('5 From above', Q(-38, -45, 50), Q(16, 10, 8), 30), ('6 Tower top', Q(-28, -14, 32), Q(3.6, 11.3, 32), 34)),
       ground=(.18, .20, .11), sun=(50, 20), relief=(XS, XS, ROWS))
