"""Build the Stuttgart tram museum, the former depot in Bad Cannstatt, from its OpenStreetMap outline; façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import landmark_building
from landmark_building import V, Wall, arch, beam, face, finish, flat, letters, mat, pick, settle, start, turned, walls

start('Straßenbahnmuseum Bad Cannstatt')

BRICK = mat('Red-brown clinker', (.37, .185, .14), .92)
PATCH = [mat('Darker clinker', (.335, .165, .125), .92), mat('Lighter clinker', (.405, .21, .16), .92)]
BAND = mat('Pale concrete bands', (.58, .54, .46), .9)
ROOF = mat('Grey-green sheet roof', (.25, .28, .27), .85, .1)
SEAM = mat('Roof seams', (.18, .205, .20), .85, .1)
SKY = mat('Roof lights', (.34, .42, .45), .25, .3)
GLASS = mat('Industrial glazing', (.09, .115, .12), .25, .3)
FRAME = mat('Green steel frames', (.10, .16, .125), .6, .2)
WHITE = mat('White window frames', (.76, .75, .72), .7)
BLIND = mat('White blinds', (.70, .69, .65), .8)
SHADE = mat('Dark interior', (.03, .028, .027), .95)
GATE = mat('Grey roller gate', (.34, .36, .37), .6, .3)
RED = mat('Red gate beam', (.36, .06, .045), .7)
RUST = mat('Rust-brown sign', (.13, .045, .03), .8)
EDGE = mat('Dark eaves', (.07, .06, .055), .8)
YELLOW = mat('Tram yellow', (.80, .56, .03), .4)
CREAM = mat('Tram cream', (.78, .74, .60), .4)

# OSM ways 408910664 and 408910653–408910661, © OpenStreetMap contributors (ODbL), metres around 48.79931, 9.21887
DEEP, EAVE, RIDGE = -3, 5.6, 8.4


def brick(w, u0, u1, z0, z1, o=0):
    w.face(BRICK, u0, u1, z0, z1, o)
    for k in range(int((u1 - u0) * (z1 - z0) / 5)):                # uneven clinker
        a = u0 + (u1 - u0 - 1.3) * pick(k, w.a.x, 1)
        z = z0 + (z1 - z0 - .4) * pick(k, w.a.y, 2)
        if u1 - u0 > 1.6 and z1 - z0 > .6:
            w.face(PATCH[k % 2], a, a + 1.2, z, z + .3, o + .008)


def hall_wall(w, z1=EAVE, bay=6.2, glazed=True, a=0, b=None):
    "brick wall with bands of factory windows below a concrete lintel"
    b = w.L if b is None else b
    brick(w, a, b, DEEP, z1)
    if not glazed or b - a < 5:
        return
    n = round((b - a) / bay)
    m = (b - a) / n
    w.box(BAND, a, b, 3.75, 4.0, 0, .06)
    for k in range(n):
        u0, u1 = a + m * k + .45, a + m * (k + 1) - .45
        w.face(GLASS, u0, u1, 1.75, 3.75, .02)
        panes = 6
        for j in range(panes + 1):
            u = u0 + (u1 - u0) * j / panes
            w.box(FRAME, u - .035, u + .035, 1.75, 3.75, .02, .07)
        w.box(FRAME, u0, u1, 1.7, 1.8, .02, .1)
        w.box(FRAME, u0, u1, 2.9, 2.96, .02, .07)
    for k in range(0, n + 1, 2):                                      # rain pipes
        u = min(max(a + m * k, a + .15), b - .15)
        w.box(GATE, u - .06, u + .06, 0, z1, 0, .12)


def gabled(group, q, hip0, hip1, lights=True):
    "gabled roof over a skewed strip: q runs along one eave and back along the other; a hip at an end where a length is given"
    a, b, c, d = (V((*p, EAVE)) for p in q)
    along = ((b + c) / 2 - (a + d) / 2).normalized()
    r0, r1 = (a + d) / 2 + along * hip0, (b + c) / 2 - along * hip1
    r0.z = r1.z = RIDGE
    face(group, ROOF, a, b, r1, r0)
    face(group, ROOF, c, d, r0, r1)
    for p, s, hip in ((d, a, r0), (b, c, r1)):
        face(group, ROOF if (hip0 if hip is r0 else hip1) else BRICK, p, s, hip)
    for s, e in ((a, b), (d, c)):
        n = int((e - s).length / 3)
        for k in range(1, n):
            t = k / n
            foot, head = s.lerp(e, t), r0.lerp(r1, t)
            beam(group, SEAM, foot, head, .06)
        beam(group, EDGE, s, e, .22, .2)
    beam(group, SEAM, r0, r1, .3)
    if lights:                                                        # strip of roof lights beside the ridge
        up = lambda p, side, t: p.lerp(side, t) + V((0, 0, .14))
        p0, p1 = r0.lerp(r1, .04), r0.lerp(r1, .97)
        e0, e1 = d.lerp(c, .06), d.lerp(c, .97)
        face(group, SKY, up(p0, e0, .08), up(p1, e1, .08), up(p1, e1, .30), up(p0, e0, .30))
        n = 24
        for k in range(n + 1):
            beam(group, SEAM, up(p0.lerp(p1, k / n), e0.lerp(e1, k / n), .08), up(p0.lerp(p1, k / n), e0.lerp(e1, k / n), .30), .1)


# ---- three long halls and the diagonal hall ------------------------------------------------------------------------------------------------------------
H = 'Tram halls'
strips = (((-72.4, -45.5), (34.5, -32.1), (31.3, -7.1), (-58.8, -19.3)), ((-58.8, -19.3), (31.3, -7.1), (28.6, 14.5), (-37.7, 5.3)),
          ((-37.7, 5.3), (28.6, 14.5), (25.6, 37.8), (-14.0, 32.8)))
for i, q in enumerate(strips):
    gabled(H, q, 9, 0)
    hall_wall(Wall(H, q[1], q[2]))
hall_wall(Wall(H, *strips[0][:2]))
diagonal = ((-73.6, -36.5), (-14.0, 32.8), (-34.0, 49.8), (-95.7, -22.2))
gabled(H, diagonal, 7, 7, lights=False)
hall_wall(Wall(H, diagonal[2], diagonal[3]))
flat(H, ROOF, [(-73.6, -36.5), (-72.4, -45.5), (-58.8, -19.3)], EAVE)
for k in range(9):                                                    # small roof windows along the inner slope
    a, d = V((*diagonal[0], EAVE)).lerp(V((*diagonal[1], EAVE)), (k + 1.6) / 11), V((*diagonal[3], EAVE)).lerp(V((*diagonal[2], EAVE)), (k + 1.6) / 11)
    p = a.lerp(d, .16)
    z = EAVE + (RIDGE - EAVE) * .32
    side = (d - a).normalized()
    along = V((-side.y, side.x, 0))
    q = [(*(p + along * s + side * t).xy, z + h) for s, t, h in ((-.7, -.4, -.05), (.7, -.4, -.05), (.7, .5, .45), (-.7, .5, .45))]
    face(H, SKY, *(q if (V(q[1]) - V(q[0])).cross(V(q[2]) - V(q[1])).z > 0 else q[::-1]))
low = turned([(-34.0, 49.8), (-14.0, 32.8), (25.6, 37.8), (25.2, 40.7), (-26.7, 48.7)])
for w in walls(H, low):
    brick(w, 0, w.L, DEEP, 3.3)
    if w.L > 20:
        for k in range(int(w.L / 4)):
            w.face(GLASS, 1 + 4 * k, 3.6 + 4 * k, 1.3, 2.6, .03)
    w.box(EDGE, 0, w.L, 3.2, 3.45, -.1, .15)
flat(H, ROOF, low, 3.4)
shed = turned([(33.4, -22.9), (37.9, -22.4), (39.0, -31.5), (34.5, -32.1)])
for w in walls(H, shed):
    brick(w, 0, w.L, DEEP, 3.6)
flat(H, ROOF, shed, 3.6)

# ---- gate front with the clock ------------------------------------------------------------------------------------------------------------------------
G = 'Gate front'
front = Wall(G, (-95.7, -22.2), (-86.1, -30.3))
brick(front, 0, front.L, 4.6, EAVE + .5)
brick(front, 0, 1.4, DEEP, 4.6)
brick(front, 8.6, front.L, DEEP, 4.6)
front.face(SHADE, 1.4, 8.6, DEEP, 4.6, -4.0)
front.shelf(SHADE, 1.4, 8.6, 4.5, -4.0, 0)
front.box(GATE, 1.4, 8.6, 3.95, 4.6, -.3, -.05)
front.box(RED, 1.2, 8.8, 4.5, 4.75, 0, .18)
for u, s in ((1.4, 1), (8.6, -1)):
    q = [front.p(u, DEEP, 0), front.p(u, DEEP, -4.0), front.p(u, 4.6, -4.0), front.p(u, 4.6, 0)]
    face(G, BRICK, *q[::s])
front.box(EDGE, -.2, front.L + .1, EAVE + .45, EAVE + .7, -.6, .25)
flat(G, ROOF, turned([(-95.7, -22.2), (-86.1, -30.3), (-80, -29.5), (-90, -20.5)]), EAVE + .5)
c = [front.p(5 + .5 * math.cos(a), 5.4 + .5 * math.sin(a), .1) for a in (math.pi * k / 8 for k in range(16))]
face(G, WHITE, *c)
for a, r in ((.4, .38), (1.9, .28)):
    beam(G, SHADE, front.p(5, 5.4, .12), front.p(5 + r * math.cos(a), 5.4 + r * math.sin(a), .12), .05, .02)
# An old yellow tram looks out of the gate.
mid, back = V(front.p(5, 0, 0)[:2]), -front.n
side = V((-back.y, back.x)) * 1.1
nose = mid + front.n * 1.2
tram = turned([tuple(nose - side), tuple(nose + side), tuple(nose + side + back * 5), tuple(nose - side + back * 5)])
for w in walls(G, tram):
    w.face(SHADE, 0, w.L, .25, .7)
    w.face(YELLOW, 0, w.L, .7, 1.75)
    w.face(CREAM, 0, w.L, 1.75, 3.2)
    w.box(SHADE, 0, w.L, 1.72, 1.8, 0, .02)
    n = 3 if w.L < 3 else 5
    for k in range(n):
        w.face(GLASS, w.L * (k + .1) / n, w.L * (k + .9) / n, 1.95, 2.85, .02)
flat(G, CREAM, tram, 3.25)
f = Wall(G, tuple(nose - side), tuple(nose + side))
f = f if f.n.dot(front.n) > 0 else Wall(G, tuple(nose + side), tuple(nose - side))
f.face(CREAM, .62, 1.58, .95, 1.2, .03)
face(G, WHITE, *[f.p(1.1 + .16 * math.cos(math.pi * k / 5), 1.45 + .16 * math.sin(math.pi * k / 5), .04) for k in range(10)])

# ---- five-storey staff building ----------------------------------------------------------------------------------------------------------------------------
M, TOP = 'Staff building', 14.6
main = turned([(-86.1, -30.4), (-74.6, -29.0), (-72.4, -45.5), (-84.0, -47.0)])
for w in walls(M, main):
    brick(w, 0, w.L, DEEP, TOP)
    long = w.L > 13
    for z in (5.05, 7.45, 8.05, 10.0, 10.6, 12.55, 13.15):
        w.box(BAND, -.04, w.L + .04, z, z + .13, 0, .05)
    n = 4 if long else 3
    for k in range(5 if long else 4):
        u = w.L * (k + .5) / (5 if long else 4)
        w.box(WHITE, u - .4, u + .4, 4.15, 5.0, 0, .05)
        w.face(GLASS, u - .32, u + .32, 4.22, 4.93, .06)
    for i, z in enumerate((6.05, 8.5, 11.05)):
        for k in range(n):
            u = w.L * (k + .5) / n
            h = .85 if (k == 0 and long) else .6
            w.box(WHITE, u - h, u + h, z, z + 1.4, 0, .06)
            shut = pick(k, i, w.a.x) > .7
            w.face(BLIND if shut else GLASS, u - h + .08, u + h - .08, z + .08, z + 1.32, .07)
            if not shut:
                w.box(WHITE, u - .035, u + .035, z, z + 1.4, .07, .1)
    w.box(BAND, -.5, w.L + .5, TOP - .1, TOP + .25, -.4, .5)
centre = sum((V(p) for p in main), V((0, 0))) / 4
q = [V(p) + (V(p) - centre).normalized() * .6 for p in main]
for a, b in zip(q, q[1:] + q[:1]):
    face(M, ROOF, (*a, TOP + .25), (*b, TOP + .25), (*b.lerp(centre, .92), TOP + 1.5), (*a.lerp(centre, .92), TOP + 1.5))
flat(M, ROOF, [tuple(a.lerp(centre, .92)) for a in q], TOP + 1.5)
for t, s in ((.25, .3), (.7, .35), (.5, -.35)):
    p = V(main[0]).lerp(V(main[1]), .5 + s) .lerp(V(main[3]).lerp(V(main[2]), .5 + s), t)
    for w in walls(M, [(p.x - .35, p.y - .35), (p.x + .35, p.y - .35), (p.x + .35, p.y + .35), (p.x - .35, p.y + .35)]):
        w.face(BRICK, 0, w.L, TOP + .3, TOP + 2.3)
    flat(M, SHADE, [(p.x - .35, p.y - .35), (p.x + .35, p.y - .35), (p.x + .35, p.y + .35), (p.x - .35, p.y + .35)], TOP + 2.3)

# ---- open arcade in front ------------------------------------------------------------------------------------------------------------------------------------
A, AT = 'Arcade', 3.9
porch = turned([(-99.1, -40.1), (-85.3, -38.3), (-84.0, -47.0), (-98.0, -48.8)])
flat(A, BAND, porch, .06)
for w in walls(A, porch):
    if w.n.x > .8:
        continue
    if w.n.y < -.8:                                                     # street side: small windows
        brick(w, 0, w.L, DEEP, AT)
        for k in range(6):
            u = 1.4 + 2.2 * k
            w.box(WHITE, u - .5, u + .5, 1.3, 3.0, 0, .05)
            w.face(GLASS, u - .42, u + .42, 1.38, 2.92, .06)
        continue
    n = 5 if w.n.y > .8 else 3
    w.face(BRICK, 0, w.L, DEEP, .06)
    w.face(BRICK, 0, w.L, 3.2, AT)
    w.shelf(SHADE, 0, w.L, 3.2, -.5, 0)
    for k in range(n + 1):
        u = .3 + (w.L - .6) * k / n
        w.box(BRICK, u - .3, u + .3, 0, 3.2, -.55, 0)
        if k < n:
            for j in range(9):                                           # upright bricks over the openings
                a = u + .3 + ((w.L - .6) / n - .6) * j / 9
                w.face(PATCH[j % 2], a, a + .14, 3.2, 3.5, .01)
    w.face(SHADE, .3, w.L - .3, .06, 3.2, -2.8)
for w in walls(A, porch):
    w.box(EDGE, -.35, w.L + .35, AT, AT + .22, -.3, .4)
flat(A, ROOF, porch, AT + .2)

# ---- sign mast, gate piers and overhead-line mast -------------------------------------------------------------------------------------------------------------------
S = 'Sign'
sx, sy = -101.5, -35.0
blade = [(sx - .5, sy - .5), (sx + .5, sy - .5), (sx + .5, sy + .5), (sx - .5, sy + .5)]
for w in walls(S, blade):
    w.face(RUST, 0, w.L, 1.2, 8.4)
    letters(S, WHITE, 'Straßenbahnmuseum', .86, lambda x, y, w=w: w.p(.5 + x, 4.8 + y, .03), .95, vertical=True)
flat(S, RUST, blade, 8.4)
for x, y in ((sx - .3, sy), (sx + .3, sy)):
    beam(S, GATE, (x, y, DEEP), (x, y, 1.25), .16)
for x, y in ((-103.5, -40), (-100.5, -29)):
    for w in walls(S, [(x - .5, y - .5), (x + .5, y - .5), (x + .5, y + .5), (x - .5, y + .5)]):
        w.face(BRICK, 0, w.L, DEEP, 1.6)
    flat(S, BAND, [(x - .5, y - .5), (x + .5, y - .5), (x + .5, y + .5), (x - .5, y + .5)], 1.62)

# The app's terrain falls evenly from the staff building to the far end of the halls, so the whole depot leans with it.
FALL = -.037
for vs, _, _ in landmark_building.batches.values():
    for k, (x, y, z) in enumerate(vs):
        vs[k] = (x, y, z + FALL * (x + 30))

XS = list(range(-120, 121, 40))
Z0 = 223.4
ROWS = [[z - Z0 for z in r] for r in (
    (223.0, 222.6, 221.8, 221.0, 220.4, 220.4, 220.9), (224.3, 224.0, 223.1, 221.7, 220.4, 220.0, 220.7), (225.4, 225.3, 224.2, 222.2, 220.4, 219.9, 220.8),
    (225.4, 225.3, 224.0, 222.3, 220.8, 220.5, 221.5), (224.8, 224.5, 223.2, 222.1, 221.3, 221.6, 222.6), (224.5, 224.1, 223.0, 222.2, 221.9, 222.3, 223.0),
    (224.7, 224.1, 223.3, 222.8, 222.6, 222.5, 222.7))]
settle(XS, XS, [[z - 2.6 for z in r] for r in ROWS])               # the app's street lies up to 2 m below the yard
finish('strassenbahnmuseum', '48.79931, 9.21887; x east, y north, z = 0 at 223.4 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); façades after photographs',
       (('1 Entrance yard', (-138, -44, 5), (-88, -34, 7), 26), ('2 From the tracks', (-128, -84, 5), (-76, -36, 7), 28),
        ('3 Street side', (10, -86, 4), (-34, -40, 4), 26), ('4 From above', (-110, -120, 80), (-34, -4, 3), 30),
        ('5 Gate', (-108, -40, 4), (-88, -26, 5), 26), ('6 North-west side', (-96, 62, 9), (-50, 6, 4), 26)),
       ground=(.26, .26, .25), sun=(48, -40), relief=(XS, XS, ROWS))
