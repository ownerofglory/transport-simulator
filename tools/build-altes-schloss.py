"""Build the Altes Schloss from its OpenStreetMap outline; the floor plan of 1896 and photographs give the details."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, settle, arcade, arch, beam, face, finish, flat, hip, mat, pick, start, turned, turning, walls

start('Altes Schloss')

STONE = mat('Castle sandstone', (.43, .325, .20), .92)
PALE = mat('Pale sandstone', (.53, .43, .28), .9)
BLOCK = mat('Reddish sandstone blocks', (.36, .235, .145), .95)
TRIM = mat('Stone trim', (.50, .40, .26), .85)
RED = mat('Red roof tiles', (.40, .105, .05), .9)
BROWN = mat('Brown roof tiles', (.17, .085, .06), .9)
COPPER = mat('Green copper', (.21, .40, .33), .7, .2)
GLASS = mat('Window glass', (.07, .10, .13), .1, .3)
WHITE = mat('White window bars', (.74, .73, .69), .6)
SHADE = mat('Shaded gallery', (.16, .12, .08), .95)
PLINTH = mat('Foundation stone', (.29, .23, .15), .95)

# OSM relation 22988, © OpenStreetMap contributors (ODbL), metres east/north of 48.7775, 9.18.
HALL = [(-29.0, -98.2), (-2.2, -48.4), (-19.3, -30.6), (-47.2, -85.4)]         # Dürnitz, towards Karlsplatz
NORTH = [(-14.0, -25.7), (-43.6, -3.4), (-50.4, -13.6), (-23.2, -37.9)]        # towards the Planie
WEST = [(-44.7, -2.6), (-61.9, -29.0), (-50.2, -36.6), (-33.0, -10.2)]         # towards Schillerplatz, lower part
GATE = [(-63.4, -32.0), (-81.6, -60.9), (-69.8, -68.4), (-51.6, -39.5)]        # the same, higher part
CHAPEL = [(-80.2, -68.2), (-49.7, -89.9), (-41.2, -78.0), (-71.7, -56.3)]
STAIR = [(-34.9, -61.3), (-28.2, -48.5), (-34.2, -45.2), (-40.9, -58.1)]       # riders' stair in the courtyard
LINK = [(-61.6, -29.1), (-63.1, -31.9), (-51.6, -39.5), (-50.2, -36.6)]             # low joint between the two
ANNEX = [(-28.0, -48.0), (-20.8, -33.5), (-29.5, -33.8), (-36.7, -44.2)]
TOWERS = [(-28.2, -97.6, 8.3, 22.0, 8.5, BROWN), (-1.7, -47.3, 7.35, 21.5, 7.5, BROWN), (-84.3, -65.2, 5.05, 21.0, 8.0, RED)]
SOLID = [turned(p) for p in (HALL, NORTH, WEST, GATE, CHAPEL, STAIR, ANNEX, LINK)]


def inside(x, y, poly):
    return all((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) > -.2 for a, b in zip(poly, poly[1:] + poly[:1]))


def hidden(w, u, own=None):
    x, y, _ = w.p(u, 0, .5)
    return (any(p is not own and inside(x, y, p) for p in SOLID)
            or any(math.hypot(x - t[0], y - t[1]) < t[2] + .3 for t in TOWERS))


def window(w, u, z0, z1, half=.55, o=0):
    w.box(TRIM, u - half - .2, u + half + .2, z0 - .2, z1 + .2, o, o + .09)
    w.face(GLASS, u - half, u + half, z0, z1, o + .1)
    for k in (-1, 0, 1):
        w.face(WHITE, u + k * half * .94 - .035, u + k * half * .94 + .035, z0, z1, o + .12)
    for t in (0, .5, 1):
        z = z0 + (z1 - z0) * t
        w.face(WHITE, u - half, u + half, z - .035, z + .035, o + .12)


def masonry(w, m, z0, z1, amount, own=None):
    "single darker and redder blocks scattered over the wall"
    for k in range(int(w.L * (z1 - z0) * amount)):
        u, row = pick(k, w.L, 1) * (w.L - 1.6) + .2, int(pick(k, w.L, 2) * (z1 - z0) / .5)
        if not hidden(w, u + .5, own):
            w.face(m, u, u + .7 + pick(k, w.L, 3) * .7, z0 + row * .5, z0 + row * .5 + .46, .03)


def gallery(w, eave):
    "three storeys of arches in front of the courtyard wall"
    w.face(SHADE, 0, w.L, 0, eave, -2.7)
    n, tiers = max(3, round(w.L / 3.9)), ((0, 2.5, 4.3), (4.3, 6.6, 8.2), (8.2, 10.3, eave))
    for z0, spring, top in tiers:
        half = w.L / n / 2 - .3
        arcade(w, PALE, [w.L * (k + .5) / n for k in range(n)], half, z0, min(spring, top - half - .35), top, 0, 0, w.L, 8, .5)
        w.shelf(PALE, 0, w.L, top - .15, -2.7, 0)
        if z0:
            w.shelf(PALE, 0, w.L, z0 + .02, -2.7, 0, up=True)
            w.box(PALE, 0, w.L, z0, z0 + 1.0, -.35, -.1)
        w.box(TRIM, 0, w.L, top - .2, top, 0, .22)


def block(g, poly, eave, rise, tiles, stone, rows, pitch=3.9, court=None, inset=None, blocks=.12):
    poly = turned(poly)
    own = next((p for p in SOLID if p == poly), None)
    for w in walls(g, poly):
        w.face(PLINTH, 0, w.L, -7, 0)
        x, y, _ = w.p(w.L / 2, 0)
        if court and w.n.dot(V(court) - V((x, y))) > 0 and w.L > 20:
            gallery(w, eave)
            continue
        w.face(stone, 0, w.L, 0, eave)
        masonry(w, BLOCK, .5, eave - .6, blocks, own)
        w.box(TRIM, -.3, w.L + .3, eave - .3, eave, 0, .4)
        n = max(1, round(w.L / pitch))
        for k in range(n):
            u = w.L * (k + .5) / n
            if hidden(w, u, own):
                continue
            for z0, z1 in rows:
                window(w, u, z0, z1)
    q = [V(p) for p in poly]
    c = sum(q, V((0, 0))) / 4
    return hip(g, tiles, [tuple(p + (p - c).normalized() * .8) for p in q], eave - .05, eave + rise, inset)


def zwerch(w, u, half, eave, tiles, stone, h=3.0, depth=6):
    "wide dormer flush with the wall, under its own hipped roof"
    w.box(stone, u - half, u + half, eave, eave + h, -depth, .02)
    for s in (-1, 1):
        window(w, u + s * half * .42, eave + .9, eave + 2.3, .42, .02)
    pts = [w.p(u - half - .5, 0, .6)[:2], w.p(u + half + .5, 0, .6)[:2], w.p(u + half + .5, 0, -depth)[:2], w.p(u - half - .5, 0, -depth)[:2]]
    hip(w.g, tiles, pts, eave + h, eave + h + 2.3)


COURT = (-46, -48)
facing = lambda ws, d: max(ws, key=lambda w: w.n.dot(V(d)))
three = ((1.5, 2.8), (5.0, 7.0), (9.2, 11.2))
G = 'Dürnitz'
block(G, HALL, 15.5, 11.5, RED, PALE, (), inset=6, blocks=.03)
w = facing(walls(G, turned(HALL)), (.88, -.475))
for k in range(9):                                              # pairs of tall windows in two rows
    u = 10.6 + k * 2.75 if k < 9 else 0
    for z0, z1 in ((8.2, 10.0), (12.2, 14.0)):
        if u < 34.5:
            for s in (-.62, .62):
                window(w, u + s, z0, z1, .46)
for u in (15, 23, 30):                                          # pointed openings of the hall
    face(G, TRIM, *[w.p(u + x, z, .05) for x, z in ((-1.05, 3.2), (1.05, 3.2), (1.05, 5.4), (.6, 6.4), (0, 7.0), (-.6, 6.4), (-1.05, 5.4))])
    face(G, SHADE, *[w.p(u + x, z, .08) for x, z in ((-.75, 3.4), (.75, 3.4), (.75, 5.3), (.42, 6.1), (0, 6.6), (-.42, 6.1), (-.75, 5.3))])
for u in (43.0, 45.4):
    for z0, z1 in ((9.4, 11.2), (12.6, 14.2)):
        window(w, u, z0, z1, .5)
w = facing(walls(G, turned(HALL)), (.72, .69))
for k in range(5):
    for z0, z1 in ((8.2, 10.0), (12.2, 14.0)):
        u = w.L * (k + .5) / 5
        if not hidden(w, u, SOLID[0]):
            window(w, u, z0, z1)
w = facing(walls(G, turned(HALL)), (.88, -.475))
half = 12.6
for row in range(3):                                            # small dormers in the red roof
    d = 2.4 + row * 3.1
    for k in range(9 - row):
        u = 9 + row * 2.6 + k * 5.3
        if u < w.L - 8:
            z = 15.5 + d * 11.5 / half
            w.box(RED, u - .6, u + .6, z - .3, z + 1.0, -d - 1.6, -d + .5)
            w.face(GLASS, u - .4, u + .4, z + .05, z + .8, -d + .53)
for u0, u1, o, top in ((35.3, 40.4, 3.0, 15.0), (47.8, 53.4, 4.4, 15.5)):   # bays with scrolled gables
    w.box(STONE, u0, u1, 6, top, 0, o)
    m, h = (u0 + u1) / 2, (u1 - u0) / 2
    outline = [(-h, 0), (h, 0), (h, 1.0), (h * .62, 1.5), (h * .62, 3.2), (h * .3, 3.7), (h * .22, 4.5), (0, 4.9), (-h * .22, 4.5), (-h * .3, 3.7), (-h * .62, 3.2), (-h * .62, 1.5), (-h, 1.0)]
    face(G, STONE, *[w.p(m + x, top + z, o) for x, z in outline])
    face(G, STONE, *[w.p(m + x, top + z, o - .4) for x, z in outline[::-1]])
    for (x0, z0), (x1, z1) in zip(outline[1:], outline[2:]):
        face(G, TRIM, w.p(m + x0, top + z0, o), w.p(m + x0, top + z0, o - .4), w.p(m + x1, top + z1, o - .4), w.p(m + x1, top + z1, o))
    window(w, m, top + 1.4, top + 2.8, .5, o)
    window(w, m, 10.6, 13.2, .7, o)
    for s in (-1, 1):                                            # saddle roof running back into the hall roof
        q = [w.p(m + s * (h + .3), top, -4), w.p(m + s * (h + .3), top, o - .35), w.p(m, top + 3.4, o - .35), w.p(m, top + 3.4, -4)]
        face(G, RED, *q[::-s])

G = 'Terrace'
terrace = turned([(-13.9, -70.1), (-4.9, -75.0), (6.3, -54.3), (1.5, -50.0), (-3.0, -50.0)])
for t in walls(G, terrace):
    t.face(PLINTH, 0, t.L, -7, 0)
    t.face(PALE, 0, t.L, 0, 8.6)
    if t.L < 7 and t.n.x < .5 or hidden(t, t.L / 2):
        continue
    for z0, z1, o in ((2.9, 3.15, .15), (6.4, 6.6, .12), (8.3, 8.7, .3)):
        t.box(TRIM, -.1, t.L + .1, z0, z1, 0, o)
    n = max(2, round(t.L / 4))
    for k in range(n):
        u = t.L * (k + .5) / n
        window(t, u, 4.0, 5.7, .55)
        t.face(GLASS, u - .4, u + .4, .7, 1.5, .03)
        arch(t, GLASS, u, .32, 7.4, 7.45, .04, 8)
    t.box(TRIM, 0, t.L, 9.6, 9.8, -.3, .05)                      # balustrade
    for k in range(int(t.L / .42)):
        t.box(TRIM, .42 * k + .1, .42 * k + .3, 8.7, 9.6, -.22, -.05)
flat(G, TRIM, terrace, 8.6)

G = 'Wings'
block(G, NORTH, 13.5, 8.5, BROWN, STONE, three, court=COURT, blocks=.2)
block(G, WEST, 13.5, 8.0, BROWN, STONE, three, court=COURT, blocks=.2)
block(G, GATE, 16.0, 7.5, RED, STONE, (*three, (13.0, 14.8)), court=COURT, blocks=.2)
block(G, CHAPEL, 12.6, 7.5, BROWN, STONE, ((8.6, 10.6),), pitch=4.5, court=COURT, blocks=.2)
w = facing(walls(G, turned(NORTH)), (.6, .8))
for u in (6, 14.5, 24, 32.5):
    zwerch(w, u, 2.2, 13.5, BROWN, STONE)
w = facing(walls(G, turned(WEST)), (-.84, .54))
for u in (7, 15.8, 24.5):
    zwerch(w, u, 2.4, 13.5, BROWN, STONE)
arch(w, SHADE, w.L - 4, 1.7, 0, 2.7, .06)
w = facing(walls(G, turned(GATE)), (-.84, .54))
for u in (5, 14, 23):
    zwerch(w, u, 2.5, 16.0, RED, STONE)
arch(w, TRIM, 7, 2.3, 0, 2.9, .06)                                 # gate to the courtyard
arch(w, SHADE, 7, 1.8, 0, 2.9, .1)
w = facing(walls(G, turned(CHAPEL)), (-.58, -.815))
for u in (6.5, 11.5, 28, 33):                                      # tall chapel windows beside the choir
    face(G, TRIM, *[w.p(u + x, z, .05) for x, z in ((-1.0, 2.6), (1.0, 2.6), (1.0, 6.2), (.55, 7.3), (0, 7.9), (-.55, 7.3), (-1.0, 6.2))])
    face(G, GLASS, *[w.p(u + x, z, .08) for x, z in ((-.7, 2.9), (.7, 2.9), (.7, 6.1), (.38, 6.95), (0, 7.4), (-.38, 6.95), (-.7, 6.1))])
for w in walls(G, turned(LINK)):
    w.face(PLINTH, 0, w.L, -7, 0)
    w.face(STONE, 0, w.L, 0, 12)
    w.box(TRIM, 0, w.L, 11.7, 12, 0, .2)
flat(G, PLINTH, turned(LINK), 12)
block('Courtyard', STAIR, 9.0, 3.6, RED, PALE, ((2, 3.4), (5.6, 7.2)), blocks=.05)
block('Courtyard', ANNEX, 11.0, 3.6, RED, PALE, ((2, 3.4), (5.6, 7.2)), blocks=.05)
flat('Courtyard', PLINTH, turned([(-66, -60), (-44, -76), (-28, -46), (-29, -33), (-41, -24)]), .03)

G = 'Round towers'
for x, y, r, eave, rise, tiles in TOWERS:
    turning(G, PLINTH, x, y, [(r + .35, -7), (r + .35, .9), (r, 1.4)], 32)
    turning(G, PALE if tiles is BROWN else STONE, x, y, [(r, 1.4), (r, eave)], 32)
    for z in (eave * .3, eave * .62, eave * .83):
        turning(G, TRIM, x, y, [(r, z), (r + .22, z + .08), (r + .22, z + .28), (r, z + .4)], 32)
    turning(G, TRIM, x, y, [(r, eave - .7), (r + .5, eave - .1), (r + .5, eave)], 32)
    turning(G, tiles, x, y, [(r + .7, eave - .15), (r + .7, eave), (r * .62, eave + rise * .42), (r * .3, eave + rise * .74), (.02, eave + rise)], 32)
    turning(G, SHADE, x, y, [(.07, eave + rise - .1), (.05, eave + rise + 1.8), (.01, eave + rise + 1.9)], 6)
    n = round(r * 1.25)
    for i, z in enumerate((2.6, eave * .4, eave * .68, eave * .88)):
        for k in range(n):
            a = 2 * math.pi * (k + .35) / n
            e, d = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
            p = V((x, y)) + e * (r - .02)
            if any(inside(*(p + e), s) for s in SOLID):
                continue
            window(Wall(G, p - d, p + d), 1, z, z + (1.0 if i == 0 else 1.5 if i == 3 else 1.9), .5)
    if tiles is RED:                                               # windows under the top of the tower at Schillerplatz
        for k in range(8):
            a = math.pi * (k + .5) / 4
            e, d = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
            p = V((x, y)) + e * (r - .02)
            window(Wall(G, p - d, p + d), 1, eave - 2.3, eave - 1.1, .5)

G = 'Copper domes'


def dome(x, y, r, wall, h, stone, n=16):
    turning(G, PLINTH, x, y, [(r, -7), (r, .5)], n, False)
    turning(G, stone, x, y, [(r, .5), (r, wall)], n, False)
    turning(G, TRIM, x, y, [(r, wall - .3), (r + .35, wall - .05), (r + .35, wall + .1)], n)
    turning(G, COPPER, x, y, [(r + .4, wall + .05), (r * .97, wall + h * .3), (r * .8, wall + h * .62), (r * .5, wall + h * .85), (.15, wall + h)], n)
    turning(G, COPPER, x, y, [(.3, wall + h - .1), (.1, wall + h + .5), (.3, wall + h + .8), (.05, wall + h + 1.1), (.03, wall + h + 3)], 6)


dome(-63.4, -80.6, 4.3, 14.2, 3.4, STONE, 8)                       # choir of the castle church
for k in range(8):
    a, r = math.pi * k / 4 + math.pi / 8, 4.3 * math.cos(math.pi / 8)
    e, d = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
    p = V((-63.4, -80.6)) + e * (r + .01)
    w = Wall(G, p - d * 1.6, p + d * 1.6)
    if inside(*(p + e * .4), SOLID[4]):
        continue
    face(G, GLASS, *[w.p(1.6 + x, z, .05) for x, z in ((-.7, 2.8), (.7, 2.8), (.7, 7.6), (.4, 8.6), (0, 9.2), (-.4, 8.6), (-.7, 7.6))])
    w.box(TRIM, 0, 3.2, 10.2, 10.5, 0, .2)
    for s in (-.8, 0, .8):                                         # glazed gallery below the dome
        window(w, 1.6 + s, 11.2, 13.2, .3)
dome(-67.5, -62.4, 2.55, 19.0, 2.0, PALE)
dome(-41.6, -21.0, 2.3, 17.5, 1.9, PALE)

# Ground every 25 m (Terrarium tiles); z = 0 lies 251.0 m above sea level.
settle(range(-100, 26, 25), range(25, -126, -25),
       [[1.2, -0.5, -1.9, -2.8, -3.5, -3.4],
        [1.6, -0.2, -1.5, -2.3, -2.8, -2.7],
        [1.8, 0.2, -1.0, -1.6, -2.0, -2.0],
        [2.2, 0.8, -0.3, -0.8, -1.0, -1.1],
        [2.5, 1.4, 0.5, 0.2, 0.0, -0.3],
        [2.7, 1.8, 1.2, 0.9, 0.7, 0.3],
        [2.4, 1.9, 1.5, 1.3, 1.0, 0.4]])
finish('altes-schloss', '48.7775, 9.18; x east, y north, z = 0 at Schillerplatz',
       'Outline © OpenStreetMap contributors (ODbL); division after the floor plan of 1896, heights estimated from photographs',
       (('1 Karlsplatz', (52, -108, 7), (-14, -72, 12.5), 27), ('2 From the air', (75, -150, 88), (-42, -55, 5), 36),
        ('3 Schillerplatz', (-136, -66, 2), (-68, -44, 11), 26), ('4 Courtyard', (45, 55, 75), (-42, -48, 5), 42)))
