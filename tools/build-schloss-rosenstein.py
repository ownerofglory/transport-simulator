"""Build Schloss Rosenstein from its OpenStreetMap outline; the floor plan of 1821 and photographs give the details."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, settle, arch, beam, face, finish, flat, hip, mat, start, turned, turning, walls

start('Schloss Rosenstein')

PLASTER = mat('Cream plaster', (.71, .64, .47), .9)
STONE = mat('Yellow sandstone', (.46, .345, .195), .85)
DARKSTONE = mat('Weathered plinth stone', (.27, .225, .15), .95)
GLASS = mat('Window glass', (.07, .10, .13), .1, .3)
FRAME = mat('White window bars', (.74, .74, .71), .6)
RECESS = mat('Shaded portico wall', (.40, .335, .22), .9)
RELIEF = mat('Carved reliefs', (.36, .27, .155), .95)
SLATE = mat('Slate roof', (.105, .11, .115), .7)
METAL = mat('Grey metal roof', (.27, .29, .30), .5, .4)
LIGHTS = mat('Rooflights', (.17, .24, .27), .1, .4)

# OSM way 13865439, © OpenStreetMap contributors (ODbL), metres east/north of 48.803, 9.205.
A, B_, C, D = (29.8, -264.4), (82.6, -318.7), (116.6, -285.6), (63.8, -231.3)
BODY = turned([A, B_, C, D])
# Ground above 248 m every 40 m (Terrarium tiles).
XS, YS = list(range(-80, 241, 40)), list(range(-120, -401, -40))
GROUND = [[6.9, 6.1, 6.5, 4.2, -1.4, -11.8, -19.9, -25.6, -27.7], [7.2, 5.5, 5.4, 3.9, -.3, -9.9, -18.0, -24.1, -26.3],
          [7.0, 5.0, 4.3, 3.0, -.2, -8.0, -15.0, -20.6, -23.7], [6.5, 4.4, 3.3, 1.9, -.6, -6.1, -11.4, -16.3, -20.0],
          [5.2, 3.8, 2.5, .9, -1.2, -4.8, -8.8, -13.0, -17.5], [3.4, 3.3, 2.0, .1, -2.0, -4.1, -6.9, -10.7, -15.9],
          [1.5, 2.0, .5, -1.5, -3.4, -4.5, -6.6, -10.2, -15.5], [0, 1.0, -.6, -2.6, -4.6, -5.5, -7.5, -11.5, -16.5]]

FLOOR, LOW, CORNICE, ATTIC = 1.3, 5.7, 6.8, 8.7      # terrace, column heads, main cornice, attic wall
HIGH, TOP = 8.6, 10.0                                 # the same for the tall middle block


def window(w, u, z0, z1, half=.62, o=0, hood=True):
    w.box(STONE, u - half - .22, u + half + .22, z0 - .22, z1 + .2, o, o + .1)
    w.face(GLASS, u - half, u + half, z0, z1, o + .11)
    for k in (-1, 0, 1):
        w.face(FRAME, u + k * half - .035, u + k * half + .035, z0, z1, o + .13)
    for t in (0, 1 / 3, 2 / 3, 1):
        z = z0 + (z1 - z0) * t
        w.face(FRAME, u - half, u + half, z - .03, z + .03, o + .13)
    if hood:
        w.box(STONE, u - half - .42, u + half + .42, z1 + .32, z1 + .52, o, o + .32)


def entablature(w, u0, u1, z0, z1, o0, o1):
    "architrave, shaded frieze and projecting cornice"
    h = z1 - z0
    w.box(STONE, u0, u1, z0, z0 + h * .72, o0, o1)
    w.box(STONE, u0 - .12, u1 + .12, z0 + h * .3, z0 + h * .36, o0, o1 + .08)
    w.box(STONE, u0 - .3, u1 + .3, z0 + h * .72, z0 + h * .86, o0, o1 + .28)
    w.box(DARKSTONE, u0 - .42, u1 + .42, z0 + h * .86, z1, o0, o1 + .42)


def column(w, u, o, z0, z1, r):
    x, y, _ = w.p(u, 0, o)
    turning('Porticoes', STONE, x, y, [(r * 1.02, z0), (r, z0 + (z1 - z0) * .33), (r * .84, z1 - .42), (r * .9, z1 - .4),
                                      (r * 1.18, z1 - .2)], 14)
    w.box(STONE, u - r * 1.2, u + r * 1.2, z1 - .2, z1, o - r * 1.2, o + r * 1.2)


def pediment(w, u, half, z, rise, o0, o1, m=METAL):
    "gable with carved field; its roof runs back to o0"
    a, b, c = w.p(u - half, z, o1), w.p(u + half, z, o1), w.p(u, z + rise, o1)
    face(w.g, STONE, a, b, c)
    k = .74
    mid = V(a).lerp(V(b), .5) + V((0, 0, rise * .13))
    face(w.g, RELIEF, *[tuple(mid + (V(p) - mid) * k + V((*(w.n * .04), 0)) + V((0, 0, rise * .02))) for p in (a, b, c)])
    x, y, zz = w.p(u, z + rise * .4, o1 + .06)
    for i in range(-4, 5):                              # figures of the relief
        h = rise * (.5 - abs(i) * .09)
        w.box(RELIEF, u + i * half * .13 - half * .04, u + i * half * .13 + half * .04, z + rise * .13, z + rise * .13 + h, o1 + .03, o1 + .16)
    for s in (-1, 1):
        beam(w.g, DARKSTONE, w.p(u + s * (half + .3), z + .06, o1 + .1), w.p(u, z + rise + .16, o1 + .1), .5, .26)
        q = [w.p(u + s * half, z, o0), w.p(u + s * half, z, o1), w.p(u, z + rise, o1), w.p(u, z + rise, o0)]
        face(w.g, m, *q[::-s])


def steps(w, u, half, o, n=8, depth=.34):
    "stair between two stone cheeks, down from the terrace"
    for k in range(n):
        w.box(DARKSTONE, u - half, u + half, -5, FLOOR * (1 - k / n), o + depth * k, o + depth * (k + 1))
    for s in (-1, 1):
        w.box(DARKSTONE, u + s * (half + .35) - .35, u + s * (half + .35) + .35, -5, FLOOR, o, o + depth * n + .2)


def niche(w, u, z, o=0):
    "arched niche with a statue"
    arch(w, RECESS, u, .62, z, z + 2.3, o + .02)
    x, y, _ = w.p(u, 0, o + .12)
    turning(w.g, STONE, x, y, [(.3, z), (.26, z + .15), (.3, z + .2), (.2, z + 1.1), (.3, z + 1.65), (.1, z + 1.9), (.15, z + 2.1), (.02, z + 2.3)], 8)


G = 'Main building'
W = walls(G, BODY)
longs = [w for w in W if w.L > 60]
shorts = [w for w in W if w.L < 60]
for w in W:
    P = Wall('Porticoes', w.p(0, 0)[:2], w.p(w.L, 0)[:2])
    mid = w.L / 2
    w.face(PLASTER, 0, w.L, FLOOR, LOW)
    entablature(w, 0, w.L, LOW, CORNICE, 0, .3)
    w.box(DARKSTONE, -1.4, w.L + 1.4, -5, FLOOR, -.5, 1.4)     # terrace all round
    w.box(STONE, 0, w.L, FLOOR, FLOOR + .5, 0, .16)
    w.box(STONE, 0, w.L, 2.35, 2.47, 0, .1)
    for u in (.75, w.L - .75):                                # corner piers
        w.box(STONE, u - .75, u + .75, FLOOR, LOW, 0, .22)
    if w in longs:
        half, reach = 3.45, 2.7
        for u in (6.1, w.L - 6.1):
            for i in range(4):
                column(P, u - half + 2 * half * i / 3, 2.1, FLOOR, LOW, .4)
            P.box(DARKSTONE, u - half - .7, u + half + .7, -5, FLOOR, 1.4, reach)
            P.face(RECESS, u - half, u + half, FLOOR, LOW, .03)
            for i in (-1, 1):
                P.box(STONE, u + i * half - .4, u + i * half + .4, FLOOR, LOW, 0, .25)
                window(P, u + i * 1.9, 2.5, 4.9, .55, .03, False)
                niche(P, u + i * 4.75, 2.45)
            window(P, u, FLOOR, 4.9, .75, .03, False)
            entablature(P, u - half - .45, u + half + .45, LOW, CORNICE, 0, 2.5)
            pediment(P, u, half + .6, CORNICE, 1.75, -1.6, 2.7)
            steps(P, u, half - .2, reach)
        for s in (-1, 1):
            for k in range(6):
                window(w, mid + s * (10.9 + 2.68 * k + .75), 2.55, 4.75)
        # tall middle block with six columns
        h = 9.4
        m = Wall('Middle block', w.p(0, 0)[:2], w.p(w.L, 0)[:2])
        m.box(PLASTER, mid - h, mid + h, FLOOR, HIGH, -13.5, .35)
        entablature(m, mid - h, mid + h, HIGH, TOP, -13.5, .55)
        for s in (-1, 1):
            m.box(STONE, mid + s * (h - .75) - .75, mid + s * (h - .75) + .75, FLOOR, HIGH, .35, .6)
            m.box(STONE, mid + s * 7.0 - .5, mid + s * 7.0 + .5, FLOOR, HIGH, .35, .6)
        P.face(RECESS, mid - 6.5, mid + 6.5, FLOOR, HIGH, .38)
        for k in (-2, -1, 0, 1, 2):
            window(P, mid + 2.58 * k, FLOOR if abs(k) < 2 else 2.5, 4.9, .7, .38, False)
            window(P, mid + 2.58 * k, 6.1, 7.7, .6, .38, False)
        P.box(DARKSTONE, mid - 7.6, mid + 7.6, -5, FLOOR, 1.4, 4.4)
        for i in range(6):
            column(P, mid - 6.45 + 2.58 * i, 3.4, FLOOR, HIGH, .52)
        entablature(P, mid - 7.1, mid + 7.1, HIGH, TOP, 0, 4.0)
        pediment(P, mid, 7.5, TOP, 3.4, -13.0, 4.2, SLATE)
        steps(P, mid, 6.4, 4.4)
    else:
        for u in (7.1, w.L - 7.1):                            # loggias with two columns between piers
            P.face(RECESS, u - 3.1, u + 3.1, FLOOR, LOW, .03)
            window(P, u, FLOOR, 4.9, .75, .03, False)
            for i in (-1, 1):
                P.box(STONE, u + i * 3.3 - .5, u + i * 3.3 + .5, FLOOR, LOW, 0, .75)
                column(P, u + i * 1.1, .42, FLOOR, LOW, .4)
            entablature(P, u - 3.8, u + 3.8, LOW, CORNICE, 0, .8)
            steps(P, u, 2.9, 1.4)
            window(w, u + (-1 if u < mid else 1) * 4.95, 2.55, 4.75, .5)
        for k in range(8):
            window(w, mid + (k - 3.5) * 2.75, 2.55, 4.75)

# attic, set back behind the cornice
G = 'Roofs'
centre = sum((V(p) for p in BODY), V((0, 0))) / 4
flat(G, METAL, BODY, CORNICE)
attic = [tuple(V(p) + (centre - V(p)).normalized() * 1.1) for p in BODY]
for w in walls(G, attic):
    w.face(PLASTER, 0, w.L, CORNICE, ATTIC)
    w.box(DARKSTONE, -.2, w.L + .2, ATTIC, ATTIC + .22, -.3, .25)
    ends = (4.9, w.L - 4.9) if w.L > 60 else (4.4, w.L - 4.4)
    for u in ends:
        for i in (-1, 1):                                    # carved discs
            x = [w.p(u + i * 3.7 + .62 * math.cos(t * math.pi / 8), CORNICE + 1.0 + .62 * math.sin(t * math.pi / 8), .05) for t in range(16)]
            face(G, RELIEF, *x)
        if w.L < 60:
            w.box(RELIEF, u - 2.6, u + 2.6, CORNICE + .55, CORNICE + 1.5, 0, .08)
flat(G, METAL, attic, ATTIC + .1)

# middle block between the two fronts, with a rooflight, and hipped slate roofs beside the gables
w = longs[0]
depth = shorts[0].L
m = Wall('Middle block', w.p(0, 0)[:2], w.p(w.L, 0)[:2])
mid = w.L / 2
m.box(PLASTER, mid - 6.6, mid + 6.6, ATTIC, HIGH + .6, -depth + 13, -13)
at = lambda u, o: m.p(u, 0, o)[:2]
hip('Middle block', LIGHTS, [at(mid - 6.4, -13.4), at(mid + 6.4, -13.4), at(mid + 6.4, -depth + 13.4), at(mid - 6.4, -depth + 13.4)],
    HIGH + .6, HIGH + 3.2, 3, FRAME, 1.6)
for a, b in ((.5, -13.6), (-depth + 13.6, -depth - .5)):
    hip('Middle block', SLATE, [at(mid - 9.7, a), at(mid + 9.7, a), at(mid + 9.7, b), at(mid - 9.7, b)], TOP, TOP + 2.3, 5)
for s in (-1, 1):                                             # flat rooflights over the two great halls
    for k in range(3):
        o = -depth / 2 + (k - 1) * 6
        m.box(LIGHTS, mid + s * 17 - 5.5, mid + s * 17 + 5.5, ATTIC, ATTIC + .8, o - 2, o + 2)

settle(XS, YS, GROUND)
finish('schloss-rosenstein', '48.803, 9.205; x east, y north, z = 0 at 248 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); division after the floor plan of 1821, heights estimated from photographs',
       (('1 Garden front', (-5, -345, 2.2), (72, -272, 5), 30), ('2 From the air', (150, -375, 42), (74, -275, 3), 34),
        ('3 Corner portico', (16, -290, 5.5), (44, -272, 5), 24), ('4 From the Neckar', (190, -130, -20), (78, -270, 3), 40)),
       ground=(.13, .20, .07), relief=([-400, *XS, 500], [60, *YS, -700], [[r[0], *r, r[-1]] for r in (GROUND[0], *GROUND, GROUND[-1])]))
