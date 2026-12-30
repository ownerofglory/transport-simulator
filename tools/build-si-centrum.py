"""Build the SI-Centrum from OpenStreetMap outlines; façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, letters, mat, pick, plinth, start, turned, walls

start('SI-Centrum')

# Outlines © OpenStreetMap contributors (ODbL), by way number, metres east/north of 48.7232, 9.1624.
P = {
    450093150: [(-95.2, -51.7), (-99.1, -58.4), (-108.7, -52.2), (-113.3, -59.6), (-33.4, -109.6), (-28.6, -102.1), (-53.8, -86.2), (-50.2, -80.0)],
    1319032229: [(-95.2, -51.7), (-99.1, -58.4), (-93.0, -62.3), (-94.8, -65.2), (-62.2, -85.3), (-60.4, -82.1), (-53.8, -86.2), (-50.2, -80.0)],
    450093153: [(45.8, -65.6), (48.2, -66.8), (55.3, -69.3), (58.3, -65.4), (61.1, -66.9), (59.2, -69.3), (54.5, -76.4), (71.6, -86.5), (65.0, -97.9), (62.3, -96.4), (52.4, -113.0), (42.4, -106.7), (49.0, -96.1), (33.1, -86.2), (41.9, -71.9)],
    308537715: [(22.7, -96.7), (46.1, -123.4), (52.4, -113.0), (65.6, -115.7), (69.0, -95.0), (74.7, -97.1), (76.8, -93.3), (76.7, -86.4), (74.7, -80.7), (72.6, -75.6), (67.9, -70.3), (65.9, -73.8), (59.2, -69.3), (61.1, -66.9), (58.3, -65.4), (49.7, -64.8), (48.2, -66.8), (45.8, -65.6), (41.9, -71.9), (33.1, -86.2), (26.6, -94.3)],
    308537708: [(46.1, -123.4), (22.7, -96.7), (17.6, -93.0), (11.9, -90.6), (15.9, -78.0), (13.3, -77.3), (10.2, -76.5), (8.8, -84.5), (1.2, -83.4), (-7.3, -83.0), (-6.8, -91.1), (-2.5, -91.1), (-4.4, -102.5), (-14.1, -99.7), (-18.9, -96.7), (-23.7, -93.6), (-25.0, -95.8), (-28.6, -102.1), (-33.4, -109.6), (-38.1, -117.0), (-39.4, -119.1), (-36.4, -121.1), (-21.8, -130.1), (-20.5, -127.5), (-9.1, -134.6), (-10.7, -136.9), (2.7, -144.9), (2.5, -147.3), (2.7, -153.0), (-5.1, -155.0), (-3.0, -166.8), (-5.6, -171.8), (33.2, -195.7), (58.2, -156.1), (54.2, -153.8), (43.1, -146.7), (38.3, -136.2)],
    1420124676: [(36.4, -151.1), (40.6, -150.2), (42.1, -148.3), (42.4, -150.1), (53.7, -156.9), (32.3, -191.3), (-0.6, -171.1), (-4.0, -156.0), (3.3, -153.8), (4.4, -156.8), (6.5, -158.1), (11.5, -157.0), (14.3, -169.2), (11.8, -169.7), (12.6, -173.3), (16.2, -172.5), (16.7, -174.5), (38.5, -169.5), (38.2, -168.3), (38.0, -167.4), (40.0, -167.0)],
    1420124675: [(10.5, -152.6), (35.4, -146.9), (36.4, -151.1), (40.0, -167.0), (38.0, -167.4), (38.2, -168.3), (38.5, -169.5), (16.7, -174.5), (16.2, -172.5), (12.6, -173.3), (11.8, -169.7), (14.3, -169.2), (11.5, -157.0)],
    308537700: [(-117.8, -66.6), (-119.3, -69.0), (-120.3, -70.7), (-121.9, -73.2), (-127.5, -69.7), (-127.0, -68.9), (-140.3, -60.6), (-143.4, -65.2), (-152.9, -80.8), (-156.1, -85.7), (-136.5, -97.9), (-94.2, -124.3), (-82.4, -104.9), (-77.2, -95.6), (-75.8, -93.1)],
    1319032226: [(-124.4, -91.9), (-119.3, -83.7), (-109.8, -81.5), (-101.9, -86.4), (-99.6, -95.8), (-104.9, -104.4), (-114.0, -106.5), (-122.2, -101.5)],
    1319032225: [(-105.9, -102.5), (-103.6, -100.2), (-102.0, -97.3), (-101.4, -94.0), (-101.9, -90.7), (-103.4, -87.8), (-105.7, -85.4), (-108.6, -83.8), (-111.9, -83.3), (-115.2, -83.7), (-118.1, -85.2), (-120.5, -87.5), (-122.1, -90.4), (-122.6, -93.7), (-122.2, -97.0), (-120.7, -100.0), (-118.4, -102.3), (-115.5, -103.9), (-112.2, -104.5), (-108.9, -104.0)],
    1315740905: [(-139.7, -54.9), (-129.4, -38.4), (-128.1, -36.3), (-139.4, -32.8), (-139.5, -31.4), (-139.7, -30.0), (-139.9, -28.5), (-140.4, -27.0), (-141.2, -26.8), (-140.7, -29.1), (-140.4, -31.3), (-140.2, -34.5), (-140.3, -37.9), (-140.6, -41.6), (-141.3, -45.0), (-142.0, -47.2), (-142.8, -49.4), (-144.1, -52.1)],
    286558931: [(-140.3, -60.6), (-143.4, -65.2), (-152.9, -80.8), (-156.1, -85.7), (-162.6, -81.2), (-166.9, -77.4), (-168.7, -72.3), (-169.2, -67.7), (-168.3, -63.0), (-163.2, -54.9), (-160.0, -49.2), (-144.7, -58.0)],
    28778800: [(-19.4, 92.3), (-15.5, 89.8), (4.6, 122.1), (39.4, 100.5), (32.3, 88.2), (-10.5, 19.1), (-11.1, 19.0), (-45.8, 39.6), (-18.0, 85.4), (-22.1, 88.0)],
    1316748735: [(4.5, 112.3), (14.7, 106.0), (12.6, 102.7), (18.5, 99.1), (20.6, 102.4), (30.9, 96.1), (-6.5, 35.6), (-32.8, 51.8)],
    1316748734: [(3.3, 101.3), (21.4, 90.3), (10.4, 72.2), (-7.7, 83.2)],
    253836303: [(32.3, 88.2), (-10.5, 19.1), (-7.2, 17.1), (-1.2, 27.5), (9.9, 25.4), (21.2, 23.0), (26.9, 33.7), (31.7, 43.1), (54.5, 91.1), (56.4, 94.9), (58.1, 95.1), (59.6, 96.1), (59.7, 97.9), (58.6, 99.2), (60.8, 103.7), (61.4, 105.0), (53.3, 117.5), (35.2, 86.6)],
    253836302: [(31.7, 43.1), (40.3, 40.2), (39.5, 38.2), (44.1, 36.3), (45.3, 39.0), (47.1, 38.0), (46.2, 37.2), (59.9, 29.2), (63.3, 34.0), (75.4, 30.0), (81.4, 43.7), (83.5, 42.6), (93.5, 59.4), (87.4, 62.8), (89.7, 67.0), (76.6, 75.1), (78.4, 80.1), (66.2, 85.3), (66.6, 86.5), (66.4, 88.0), (65.9, 89.6), (65.0, 91.0), (63.7, 92.1), (62.3, 92.9), (60.4, 93.4), (57.9, 93.2), (56.1, 92.5), (54.5, 91.1)],
    392605673: [(85.6, 114.7), (124.3, 226.3), (129.2, 224.6), (131.4, 230.8), (136.5, 229.0), (134.3, 222.7), (138.1, 221.4), (99.5, 110.0), (95.6, 111.3), (92.6, 102.5), (66.4, 88.0), (65.9, 89.6), (65.0, 91.0), (63.7, 92.1), (62.3, 92.9), (60.4, 93.4), (57.9, 93.2), (56.1, 92.5), (54.5, 91.1), (56.4, 94.9), (58.1, 95.1), (59.6, 96.1), (59.7, 97.9), (58.6, 99.2), (60.8, 103.7), (63.7, 103.0), (64.1, 105.9), (67.3, 105.4), (69.7, 103.5), (72.3, 101.3), (77.5, 108.7), (81.5, 105.9), (83.6, 103.2), (87.7, 106.2), (90.1, 113.2)],
    35956568: [(-51.3, 43.9), (-73.9, 7.3), (-79.8, 10.9), (-86.5, 15.0), (-83.8, 19.5), (-54.9, 66.1), (-42.5, 58.4), (-47.9, 49.0), (-45.0, 47.1), (-48.1, 41.8)],
    35956569: [(-36.9, 97.2), (-34.5, 73.6), (-46.1, 72.4), (-49.0, 100.5), (-40.7, 101.4), (-40.9, 103.8), (-36.4, 104.3), (-35.7, 97.3)],
    35956570: [(-16.7, 136.1), (-16.1, 129.2), (-17.7, 129.0), (-15.5, 105.3), (-27.0, 104.2), (-29.7, 132.8), (-20.3, 133.7), (-20.5, 135.7)],
    35956571: [(2.7, 167.8), (3.4, 161.2), (2.1, 161.0), (4.5, 137.2), (-7.2, 136.0), (-10.1, 164.3), (-1.4, 165.2), (-1.6, 167.4)],
}

WHITE = mat('White cladding', (.74, .75, .75), .6)
GREY = mat('Light grey cladding', (.50, .52, .53), .6)
PLASTER = mat('Suites plaster', (.66, .64, .59), .9)
SEAM = mat('Cladding joints', (.38, .40, .41), .8)
BLUE = [mat(f'Blue curtain wall {i}', c, .1, .35) for i, c in enumerate(((.040, .095, .175), (.055, .125, .220), (.028, .066, .125)))]
SPANDREL = mat('Blue spandrels', (.070, .125, .185), .3, .2)
MULLION = mat('Aluminium mullions', (.46, .50, .54), .4, .5)
GREEN = mat('Foyer glass', (.10, .22, .24), .08, .3)
SLOPE = mat('Sloped glass roof', (.17, .27, .36), .08, .4)
STONE = mat('Dark stone', (.050, .054, .060), .5)
DARK = mat('Dark openings', (.020, .024, .028), .4)
ROOF = mat('Gravel roof', (.33, .32, .30), .95)
METAL = mat('Grey metal roof', (.40, .42, .43), .45, .4)
POST = mat('White steel', (.72, .74, .75), .5, .1)
RED = mat('Red panels', (.50, .02, .025), .6)
POSTER = mat('Musical posters', (.020, .075, .085), .5)
POSTER2 = mat('Poster lettering', (.75, .62, .25), .5)
SIGN = mat('White lettering', (.88, .88, .86), .5)
SIGN_D = mat('Dark lettering', (.045, .05, .06), .5)
NIGHT = mat('Navy sign board', (.012, .022, .050), .5)
WOOD = mat('Pool terrace', (.33, .25, .17), .9)
WATER = mat('Pool water', (.035, .20, .26), .06)
LEVEL = 3.4


def curtain(w, z0, z1, u0=0, u1=None, module=1.8, level=LEVEL, glass=BLUE, key=0):
    "curtain wall: one pane per module and floor, with spandrels and mullions in front"
    u1 = w.L if u1 is None else u1
    n, floors = max(1, round((u1 - u0) / module)), max(1, round((z1 - z0) / level))
    du, dz = (u1 - u0) / n, (z1 - z0) / floors
    for f in range(floors):
        k = 0
        while k < n:  # equal neighbours share one face
            m = lambda i: 0 if pick(i, f, key, 1) < .72 else 1 if pick(i, f, key, 2) < .6 else 2
            e = k + 1
            while e < n and m(e) == m(k):
                e += 1
            w.face(glass[m(k) % len(glass)], u0 + k * du, u0 + e * du, z0 + f * dz, z0 + (f + 1) * dz)
            k = e
        w.face(SPANDREL if glass is BLUE else MULLION, u0, u1, z0 + f * dz, z0 + f * dz + (.75 if glass is BLUE else .14), .04)
    for k in range(n + 1):
        u = min(max(u0 + k * du, u0 + .05), u1 - .05)
        w.face(MULLION, u - .05, u + .05, z0, z1, .09)


def panels(w, z0, z1, m=WHITE, du=6, dz=3.4):
    "flat cladding with joints"
    w.face(m, 0, w.L, z0, z1)
    for k in range(1, int(w.L / du) + 1):
        if k * du < w.L - .5:
            w.face(SEAM, k * du - .03, k * du + .03, z0, z1, .02)
    for k in range(1, int((z1 - z0) / dz) + 1):
        if z0 + k * dz < z1 - .5:
            w.face(SEAM, 0, w.L, z0 + k * dz - .03, z0 + k * dz + .03, .02)


def holes(w, z0, floors, n, width, height, level=LEVEL, sill=.9, u0=0, u1=None):
    u1 = w.L if u1 is None else u1
    for f in range(floors):
        for k in range(n):
            u = u0 + (u1 - u0) * (k + .5) / n
            w.face(DARK, u - width / 2, u + width / 2, z0 + f * level + sill, z0 + f * level + sill + height, .03)


def cap(group, poly, z, m=ROOF, parapet=.8, edge=WHITE):
    flat(group, m, poly, z)
    for w in walls(group, poly):
        w.face(edge, 0, w.L, z, z + parapet)
        face(group, edge, w.p(0, z), w.p(0, z + parapet), w.p(w.L, z + parapet), w.p(w.L, z))


def text(w, m, body, size, u, z, o=.15, vertical=False, spacing=1.0):
    letters(w.g, m, body, size, lambda x, y: w.p(u + x, z + y, o), spacing, vertical)


def facing(ws, a, tol=.8):
    "wall of an outline whose outside looks towards compass-style angle a (0 east, 90 north)"
    d = V((math.cos(math.radians(a)), math.sin(math.radians(a))))
    c = [w for w in ws if w.n.dot(d) > tol]
    return max(c, key=lambda w: w.L)


def poster(w, u, z, wide, high):
    w.box(DARK, u - wide / 2 - .2, u + wide / 2 + .2, z - high / 2 - .2, z + high / 2 + .2, 0, .15)
    w.face(POSTER, u - wide / 2, u + wide / 2, z - high / 2, z + high / 2, .18)
    w.face(POSTER2, u - wide * .33, u + wide * .33, z - high * .32, z - high * .18, .2)
    w.face(POSTER2, u - wide * .12, u + wide * .12, z - high * .02, z + high * .3, .2)


# --- long office slab with the SI-Centrum sign ------------------------------------------------
G = 'Office slab'
H14, H18 = 4.6 + 14 * LEVEL, 4.6 + 18 * LEVEL
wing, core = turned(P[450093150]), turned(P[1319032229])
for poly, top, base in ((wing, H14, 4.6), (core, H18, 4.6)):
    for i, w in enumerate(walls(G, poly)):
        if poly is core and w.n.y < -.5:          # above the lower roof the south side steps back in white
            w.face(GREY, 0, w.L, H14, top)
            holes(w, H14, 4, max(1, round(w.L / 3.6)), 2.0, 1.5)
            continue
        if w.L < 12.5:                            # aluminium end walls and returns
            panels(w, 0, top, GREY, 3.6)
        else:
            w.face(DARK, 0, w.L, 0, base, -.9)
            w.shelf(GREY, 0, w.L, base, -.9, 0)
            curtain(w, base, top, key=i + top)
            for k in range(int(w.L / 7.2) + 1):
                u = min(k * 7.2 + .3, w.L - .3)
                beam(G, POST, w.p(u, 0, -.3), w.p(u, base, -.3), .5)
    cap(G, poly, top, edge=GREY)
c = V((sum(p[0] for p in core) / len(core), sum(p[1] for p in core) / len(core)))
north = facing(walls(G, core), 58)
u = (c - north.a).dot(north.d)
north.box(NIGHT, u - 13, u + 13, H18 + .6, H18 + 5.2, -5.4, -4.6)
text(north, SIGN, 'SI-Centrum', 4.4, u, H18 + 2.9, -4.5, spacing=1.05)
south = Wall(G, north.p(north.L, 0)[:2], north.a)
letters(G, SIGN, 'SI-Centrum', 4.4, lambda x, y: north.p(u - x, H18 + 2.9 + y, -5.5), 1.05)

# --- hotel tower --------------------------------------------------------------------------------
G = 'Hotel tower'
tower = turned(P[450093153])
Z0, TOP = 8.2, 8.2 + 16 * LEVEL
for i, w in enumerate(walls(G, tower)):
    a = math.degrees(math.atan2(w.n.y, w.n.x))
    if w.L > 14 or 8 < w.L < 9 or 12.4 < w.L < 13:
        curtain(w, Z0 + 1.2, TOP, key=i)
        w.face(WHITE, 0, w.L, Z0, Z0 + 1.2)
    elif w.L > 11:                                # white end walls: glazed strip, name and small windows
        panels(w, Z0, TOP, WHITE, 3.3)
        if a < -90 or a > 90:
            curtain(w, Z0 + 2, TOP - 1, 1.0, w.L * .42, key=i)
            text(w, SIGN_D, 'DORMERO HOTEL', 2.3, w.L * .72, Z0 + 33, vertical=True)
        else:
            holes(w, Z0 + 2, 15, 2, 1.1, 1.2)
    else:
        panels(w, Z0, TOP, WHITE, 3.3)
flat(G, WHITE, tower[::-1], Z0)
cap(G, tower, TOP)
north = max((w for w in walls(G, tower) if w.n.y > .8 and w.L < 9), key=lambda w: w.L)
text(north, RED, 'DORMERO', 2.6, north.L * .5, Z0 + 38, vertical=True)
cx, cy = 53.5, -88.5
for i in range(24):                                # drum with the round SI sign
    a, b = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24
    q = lambda t, r, z: (cx + r * math.cos(t), cy + r * math.sin(t), z)
    face(G, BLUE[1], q(a, 4.6, TOP), q(b, 4.6, TOP), q(b, 4.6, TOP + 6.5), q(a, 4.6, TOP + 6.5))
    face(G, ROOF, (cx, cy, TOP + 6.5), q(a, 4.6, TOP + 6.5), q(b, 4.6, TOP + 6.5))
    for z in (6.4, 8.0, 9.6, 11.0):
        beam(G, MULLION, q(a, 5.9, TOP + z), q(b, 5.9, TOP + z), .16)
    if i % 3 == 0:
        beam(G, MULLION, q(a, 4.6, TOP + 4), q(a, 5.9, TOP + 6.4), .18)
        beam(G, MULLION, q(a, 5.9, TOP + 6.4), q(a, 5.9, TOP + 11.4), .18)
for heading in (150, 30, 270):
    t = math.radians(heading)
    d, s = V((math.cos(t), math.sin(t))), V((-math.sin(t), math.cos(t)))
    o = V((cx, cy)) + d * 6.3
    at = lambda x, y, e=0: (o.x + s.x * x + d.x * e, o.y + s.y * x + d.y * e, TOP + 9 + y)
    n = 26
    for k in range(n):                             # white disc with a wedge cut out behind the letters
        a, b = math.radians(25 + 290 * k / n), math.radians(25 + 290 * (k + 1) / n)
        for e, r in ((.1, 1), (-.1, -1)):
            face(G, SIGN, *[at(0, 0, e), at(3 * math.cos(a), 3 * math.sin(a), e), at(3 * math.cos(b), 3 * math.sin(b), e)][::r])
    letters(G, SIGN_D, 'SI', 1.7, lambda x, y: at(x + 1.5, y + .1, .22))

# --- shopping arcade and tower base ----------------------------------------------------------------
G = 'Arcade'
base = turned(P[308537715])
for i, w in enumerate(walls(G, base)):
    if w.L > 4:
        curtain(w, .3, 7.4, module=2.4, level=3.5, key=i)
        w.face(WHITE, 0, w.L, 7.4, 8.2, .1)
        w.face(STONE, 0, w.L, 0, .3, .05)
    else:
        panels(w, 0, 8.2)
cap(G, base, 8.2, parapet=.5)

# --- Apollo Theater -----------------------------------------------------------------------------------
G = 'Apollo Theater'
# The mapped bulge towards the street is the sloped glass entrance, built separately below.
base = turned([p for p in P[308537708] if not (p[1] > -92 and -8 < p[0] < 16)])
for i, w in enumerate(walls(G, base)):
    if w.L > 3:
        w.face(STONE, 0, w.L, 0, 7.6)
        if w.L > 7:
            curtain(w, .4, 7.0, 1.0, w.L - 1.0, 2.4, 3.3, key=i)
    else:
        w.face(STONE, 0, w.L, 0, 7.6)
cap(G, base, 7.6, parapet=.5, edge=GREY)
low, stage = turned(P[1420124676]), turned(P[1420124675])
for w in walls(G, low):
    panels(w, 7.6, 17.5, WHITE, 5)
flat(G, METAL, low, 17.5)
for w in walls(G, stage):
    panels(w, 7.6, 28, WHITE, 5)
cap(G, stage, 28)
for heading in (-75, 105):
    w = facing(walls(G, stage), heading)
    poster(w, w.L / 2, 22 if heading > 0 else 20.5, 14, 11 if heading < 0 else 8)
# The auditorium rises from the round foyer to the stage house in two metal-clad steps.
C = V((24.0, -157.0))
ring = lambda r, z, a: (C.x + r * math.cos(a), C.y + r * math.sin(a), z)
span = [math.radians(66 + (142 - 66) * k / 14) for k in range(15)]
for (r0, z0), (r1, z1), m in (((43, 7.6), (43, 9.2), GREY), ((43, 9.2), (34, 15.5), METAL), ((34, 15.5), (34, 16.8), GREY), ((34, 16.8), (20, 21), METAL), ((20, 21), (20, 22.4), GREY), ((20, 22.4), (6, 22.4), METAL)):
    grid(G, m, [[ring(r0, z0, a) for a in span], [ring(r1, z1, a) for a in span]], smooth=False)
for a, back in ((span[0], True), (span[-1], False)):   # closed ends of the fan
    pts = [ring(r, z, a) for r, z in ((43, 7.6), (43, 9.2), (34, 15.5), (34, 16.8), (20, 21), (20, 22.4), (6, 22.4), (6, 7.6))]
    face(G, GREY, *(pts if back else pts[::-1]))
# Sloped glass entrance towards the street.
E = V((5.0, -111.0))
q = lambda r, z, a: (E.x + r * math.cos(a), E.y + r * math.sin(a), z)
bays = [math.radians(48 + 84 * k / 12) for k in range(13)]
foot, crown, tall = 29.5, 20.0, 13.2
slant = lambda f, a: q(foot + (crown - foot) * f, tall * f, a)
for k in range(12):
    a, b = bays[k], bays[k + 1]
    door = 4 <= k <= 9
    f0 = .36 if door else 0
    face(G, SLOPE, slant(f0, a), slant(f0, b), slant(1, b), slant(1, a))
    if door:                                       # the entrance is cut into the slope
        x = crown + 2.5
        face(G, GREEN, q(x, 0, a), q(x, 0, b), q(x, tall * f0, b), q(x, tall * f0, a))
        face(G, STONE, q(x, tall * f0, a), q(x, tall * f0, b), slant(f0, b), slant(f0, a))
        beam(G, POST, q(x + .1, 0, a), q(x + .1, tall * f0, a), .14)
        beam(G, POST, q(x + .1, 2.6, a), q(x + .1, 2.6, b), .14)
    for f in [i / 7 for i in range(8) if i / 7 >= f0] + ([f0] if door else []):
        beam(G, MULLION, slant(f, a), slant(f, b), .12)
for k, a in enumerate(bays):
    beam(G, MULLION, slant(.36 if 5 <= k <= 9 else 0, a), slant(1, a), .16)
    if k < 12:
        face(G, SLOPE, q(crown, tall, a), q(crown, tall, bays[k + 1]), q(3, tall, bays[k + 1]), q(3, tall, a))
for a, back in ((bays[0], True), (bays[-1], False)):
    pts = [q(3, 0, a), q(foot, 0, a), q(crown, tall, a), q(3, tall, a)]
    face(G, SLOPE, *(pts if back else pts[::-1]))
    for f in (.2, .4, .6, .8):
        beam(G, MULLION, q(3, tall * f, a), slant(f, a), .1)
for a, turn in ((bays[4], -1), (bays[10], 1)):       # glazed cheeks of the doorway
    x = crown + 2.5
    face(G, GREEN, *[q(x, 0, a), q(foot, 0, a), slant(.36, a), q(x, tall * .36, a)][::turn])
mid = (bays[4] + bays[10]) / 2
letters(G, SIGN, 'STAGE APOLLO THEATER', 1.35, lambda x, y: q(foot - 3.1 - y * .7, 5.7 + y, mid + x / (foot - 3.1)), 1.0)
beam(G, POST, (24.5, -84, 0), (24.5, -84, 6), .4)
w = Wall(G, (27.5, -83.2), (21.5, -84.8))
w.box(POSTER, 0, w.L, 5.5, 12, -.3, .1)
w.face(POSTER2, 1, w.L - 1, 6.4, 7.6, .13)

# --- spa, casino and outdoor pool -----------------------------------------------------------------------
G = 'Spa'
link = turned([(-108.5, -51.6), (-129.4, -38.4), (-139.7, -54.9), (-117.8, -66.6), (-113.3, -59.6)])   # joins the slab
for i, w in enumerate(walls(G, link)):
    curtain(w, .4, 9.4, key=i)
cap(G, link, 9.4, edge=GREY)
spa = turned(P[308537700])
for i, w in enumerate(walls(G, spa)):
    w.face(WHITE, 0, w.L, 0, 7.4)
    if w.L > 5:
        holes(w, 0, 2, max(1, round(w.L / 3)), 2.2, 1.7)
cap(G, spa, 7.4)
hall = turned(P[1319032226])
for w in walls(G, hall):
    curtain(w, 7.4, 13.4, key=int(w.L * 10))
cap(G, hall, 13.4)
dome = turned(P[1319032225])
dc = V((sum(p[0] for p in dome) / len(dome), sum(p[1] for p in dome) / len(dome)))
rows = [[(*(dc + (V(p) - dc) * math.cos(t * math.pi / 2)), 13.6 + 4.2 * math.sin(t * math.pi / 2)) for p in dome + dome[:1]] for t in (0, .25, .5, .75, .97)]
grid(G, SLOPE, rows)
for k in range(0, len(dome), 2):
    for a, b in zip(rows, rows[1:]):
        beam(G, MULLION, a[k], b[k], .14)
G = 'Casino and pool'
casino = turned(P[1315740905])
for i, w in enumerate(walls(G, casino)):
    if w.L > 4:
        curtain(w, .4, 13.2, key=i)
    else:
        w.face(BLUE[0], 0, w.L, 0, 13.2)
        w.face(MULLION, 0, w.L, 6.4, 6.8, .03)
cap(G, casino, 13.2, edge=STONE)
pool = turned(P[286558931])
flat(G, WOOD, pool, .12)
pc = V((sum(p[0] for p in pool) / len(pool), sum(p[1] for p in pool) / len(pool)))
flat(G, WATER, [tuple(pc + (V(p) - pc) * .55) for p in pool], .2)
for w in walls(G, pool):
    if w.L > 1:
        w.box(WHITE, 0, w.L, 0, 2.2, -.15, 0)

# --- Palladium Theater ---------------------------------------------------------------------------------------
G = 'Palladium Theater'
main, hall, tall = turned(P[28778800]), turned(P[1316748735]), turned(P[1316748734])
for i, w in enumerate(walls(G, main)):
    panels(w, 0, 14.5, WHITE, 6)
    if w.L > 20:
        holes(w, 0, 1, max(1, round(w.L / 9)), 2.4, 2.4, sill=.1)
cap(G, main, 14.5)
for w in walls(G, hall):
    w.face(WHITE, 0, w.L, 14.5, 16.2)
    w.face(DARK, 0, w.L, 16.2, 18.4, -.25)          # window band below the roof
    w.shelf(WHITE, 0, w.L, 16.2, -.25, 0, up=True)
    w.box(WHITE, 0, w.L, 18.4, 20.2, -.25, .3)
    for k in range(1, int(w.L / 2.4) + 1):
        w.face(WHITE, k * 2.4 - .12, k * 2.4 + .12, 16.2, 18.4, -.2)
flat(G, METAL, hall, 20.2)
for w in walls(G, tall):
    panels(w, 20.2, 26.5, WHITE, 5)
    if w.L > 15:
        poster(w, w.L / 2, 23.3, 9, 4.6)
cap(G, tall, 26.5)
front = max((w for w in walls(G, main) if w.n.y < -.5), key=lambda w: w.L)
poster(front, front.L * .55, 7.8, 7, 9.5)
glass = turned(P[253836303])
for i, w in enumerate(walls(G, glass)):
    curtain(w, 0, 10.8, module=2.2, level=2.7, glass=[GREEN], key=i)
    w.face(MULLION, 0, w.L, 10.8, 11.2, .06)
flat(G, ROOF, glass, 11.2)
sign = max((w for w in walls(G, glass) if w.n.y < -.9), key=lambda w: w.L)
text(sign, SIGN, 'STAGE', 1.0, sign.L * .5, 9.3, spacing=1.7)
text(sign, SIGN, 'PALLADIUM', 1.9, sign.L * .5, 7.7, spacing=1.1)
text(sign, SIGN, 'THEATER', 1.0, sign.L * .5, 6.3, spacing=1.7)
for k in (.36, .5, .64):
    sign.box(DARK, sign.L * k - 1.3, sign.L * k + 1.3, 0, 2.6, 0, .25)
slab = [(23.1, 8.5), (15.2, 10.0), (14.3, 5.4), (22.1, 3.9)]   # glazed stair down to the car park
face(G, GREEN, (*slab[2], .1), (*slab[3], .1), (*slab[0], 3.2), (*slab[1], 3.2))
face(G, GREEN, (*slab[1], .1), (*slab[2], .1), (*slab[1], 3.2))
face(G, GREEN, (*slab[3], .1), (*slab[0], .1), (*slab[0], 3.2))
face(G, GREEN, (*slab[0], .1), (*slab[1], .1), (*slab[1], 3.2), (*slab[0], 3.2))

# --- cinema, colonnade and suites ------------------------------------------------------------------------------
G = 'Cinema'
cinema = turned(P[253836302])
for w in walls(G, cinema):
    if w.L > 3:
        panels(w, 0, 15, WHITE, 6)
    else:
        w.face(WHITE, 0, w.L, 0, 15)
cap(G, cinema, 15)
long = sorted((w for w in walls(G, cinema) if w.n.x > .5), key=lambda w: -w.L)[:2]
for w in long:
    w.face(RED, 0, w.L, .2, 4.6, .06)
    text(w, RED, 'CINEMAXX', min(2.6, w.L / 6.5), w.L * .5, 12.3)
G = 'Colonnade'
canopy = turned(P[392605673])
flat(G, POST, canopy, 4.9)
flat(G, WHITE, canopy[::-1], 4.6)
for w in walls(G, canopy):
    w.face(POST, 0, w.L, 4.6, 4.9)
    if w.L > 20:
        for k in range(int(w.L / 8) + 1):
            beam(G, POST, w.p(1 + (w.L - 2) * k / int(w.L / 8), -4, -.7), w.p(1 + (w.L - 2) * k / int(w.L / 8), 4.6, -.7), .28)
G = 'Suites'
for key in (35956568, 35956569, 35956570, 35956571):
    house = turned(P[key])
    top = 7 * 2.95 + .6
    for w in walls(G, house):
        w.face(PLASTER, 0, w.L, 0, top)
        if w.L > 5:
            holes(w, .3, 7, max(1, round(w.L / 3.4)), 1.7, 1.5, 2.95)
            for f in range(1, 7):
                w.face(SEAM, 0, w.L, f * 2.95 + .28, f * 2.95 + .36, .02)
    cap(G, house, top)

# The site falls by 9 m, so every building stands on a foundation.
for group, m, outlines in (
        ('Office slab', GREY, (wing, core)), ('Arcade', STONE, (turned(P[308537715]),)), ('Apollo Theater', STONE, (base,)),
        ('Spa', GREY, (link, spa)), ('Casino and pool', GREY, (casino, pool)), ('Palladium Theater', GREY, (main, glass)),
        ('Cinema', GREY, (cinema,)), ('Suites', GREY, [turned(P[k]) for k in (35956568, 35956569, 35956570, 35956571)]),
        ('Apollo Theater', STONE, (turned([q(foot, 0, a)[:2] for a in bays] + [q(3, 0, a)[:2] for a in bays[::-1]]),))):
    for outline in outlines:
        plinth(group, m, outline, 8)

finish('si-centrum', '48.7232, 9.1624; x east, y north, z = 0 at the forecourt',
       'Outlines © OpenStreetMap contributors (ODbL); heights partly from its floor counts, façades estimated from photographs',
       (('1 From the air', (-150, 170, 150), (-10, -50, 10), 32), ('2 From the forecourt', (-30, 5, 3.5), (22, -92, 22), 22),
        ('3 From the south', (110, -330, 45), (-5, -60, 26), 34), ('4 Palladium Theater', (26, -52, 3), (0, 50, 10), 24),
        ('5 Apollo Theater', (-8, -46, 2.2), (6, -95, 9), 24), ('6 Tower crown', (-20, -10, 62), (53, -88, 68), 80)))
