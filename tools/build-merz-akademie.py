"""Build the Merz Akademie in the Kulturpark Berg from its OpenStreetMap outline; the garden front follows a photograph, the rest aerial views."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, gabled, low_arch, mat, settle, start

start('Merz Akademie')
BRICK = mat('Red brick', (.42, .135, .07), .92)
STONE = mat('Yellow sandstone', (.55, .42, .245), .92)
SOCLE = mat('Rough sandstone', (.43, .34, .215), .95)
TILE = mat('Red roof tiles', (.36, .115, .06), .88)
EAVES = mat('Dark eaves', (.16, .09, .06), .85)
GLASS = mat('Window glass', (.06, .08, .095), .12, .3)
WHITE = mat('White frames', (.74, .73, .69), .6)
OAK = mat('Oak doors', (.15, .065, .03), .7)
STEEL = mat('Conservatory frame', (.62, .63, .62), .5, .3)
PANE = mat('Conservatory glass', (.33, .41, .43), .15, .2)
CHIMNEY = mat('Chimney brick', (.30, .11, .07), .92)

# OSM way 28290420, © OpenStreetMap contributors (ODbL), metres around 48.7892972, 9.2100669; u runs along the ridge to the south-east, v into the park
P = lambda u, v: (.9135 * u + .4067 * v, -.4067 * u + .9135 * v)
DEEP, UP, HIGH, EAVE = -8, 1.2, 5.3, 9.5                                       # foundation, ground floor, first floor, eaves


def side(g, a, b):
    return Wall(g, P(*a), P(*b))


def window(w, u, z, half=.95, h=2.5, lights=3, arch=0):
    "stone-framed window with mullions and a transom"
    if arch:
        low_arch(w, STONE, u, half + .2, z - .15, z + h, arch + .1, .04)
        low_arch(w, GLASS, u, half, z, z + h, arch, .07)
    else:
        w.face(STONE, u - half - .2, u + half + .2, z - .15, z + h + .28, .04)
        w.face(GLASS, u - half, u + half, z, z + h, .07)
    w.box(STONE, u - half - .3, u + half + .3, z - .28, z - .12, 0, .16)
    for k in range(lights + 1):
        x = u - half + 2 * half * k / lights
        w.face(WHITE, x - .05, x + .05, z, z + h, .10)
    for y in (z + .05, z + h * .64):
        w.face(WHITE, u - half, u + half, y - .05, y + .05, .11)


def dress(w, z1=EAVE, quoins=True, bands=True):
    "sandstone socle, string courses and corner stones"
    w.face(SOCLE, 0, w.L, DEEP, 0)
    w.face(SOCLE, 0, w.L, 0, UP, .05)
    w.box(STONE, 0, w.L, UP - .02, UP + .16, 0, .14)
    if bands:
        for z in (HIGH - .35, z1 - .5):
            w.box(STONE, 0, w.L, z, z + .28, 0, .1)
    if quoins:
        for k in range(int((z1 - UP - .6) / .8)):
            z, d = UP + .3 + k * .8, .95 if k % 2 else .6
            w.face(STONE, 0, d, z, z + .42, .035)
            w.face(STONE, w.L - d, w.L, z, z + .42, .035)


def rows(w, us, arch=.35, lights=3, half=.95):
    for u in us:
        window(w, u, UP + .85, half, 2.35, lights, arch)
        window(w, u, HIGH + .75, half, 2.3, lights)
        w.face(GLASS, u - .5, u + .5, .25, .8, .07)                               # basement light


def spread(L, n, rim=1.6):
    return [L / 2] if n == 1 else [rim + (L - 2 * rim) * k / (n - 1) for k in range(n)]


def copings(w, z0, z1, m=STONE):
    "sandstone edge on a gable, with a small finial"
    for a in (0, w.L):
        beam(w.g, m, w.p(a, z0 + .12, .06), w.p(w.L / 2, z1 + .14, .06), .34, .3)
    w.box(m, w.L / 2 - .35, w.L / 2 + .35, z1 - .2, z1 + .75, -.3, .3)
    for a in (0, w.L):
        w.box(m, a - .3, a + .3, z0 - .45, z0 + .5, -.25, .22)


# ---- long range with the ridge parallel to the park --------------------------------------------------------------------------------------------------
M = 'Long range'
ws = gabled(M, BRICK, TILE, [P(15, -8.65), P(15, 1.5), P(-32, 1.5), P(-32, -8.65)], EAVE, 14.6, .7, 0, edge=EAVES)
park, yard = ws[1], ws[3]
dress(park, quoins=False)
dress(yard, quoins=False)
at = lambda u: 15 - u                                                          # park front is seen from the park, so it runs westwards
rows(park, [at(u) for u in (12.6, 9.6, 6.6, 3.6, .8, -17.8, -20.7, -23.6, -26.5, -29.5)])
for u in (11.1, 8.1, 5.1, 2.2, -19.25, -22.15, -25.05, -28):                    # brick piers between the windows
    park.box(STONE, at(u) - .16, at(u) + .16, UP + .16, EAVE - .5, 0, .12)
rows(yard, [32 + u for u in (-29.5, -26.4, -23.3, -20.2, -17.1, -14, -10.5, -7.0, -3.9, 13.0)])
for u in (-1, 2.2, 5.4, 8.6, 11):
    window(yard, 32 + u, HIGH + .75, .95, 2.3)
for w, us in ((park, (8, -21, -26)), (yard, (24, 30, 37, 42, 9, 14))):           # shed dormers
    for u in us:
        u = at(u) if w is park else u
        w.box(EAVES, u - .85, u + .85, EAVE + 1.0, EAVE + 2.35, -3.4, -1.05)
        w.face(GLASS, u - .65, u + .65, EAVE + 1.35, EAVE + 2.15, -1.02)
        w.face(WHITE, u - .04, u + .04, EAVE + 1.35, EAVE + 2.15, -1.0)
        w.box(TILE, u - 1.0, u + 1.0, EAVE + 2.35, EAVE + 2.5, -4.1, -.8)

# ---- cross wings: tall ones at the ends, a lower one over the entrance -------------------------------------------------------------------------------------


def wing(g, u0, u1, v0, v1, ridge, back, front_windows):
    ws = gabled(g, BRICK, TILE, [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], EAVE, ridge, .6, -.12, edge=EAVES)
    for i, w in enumerate(ws):
        dress(w)
        if i % 2 == 0:
            copings(w, EAVE, ridge)
    return ws


for g, u0, u1, v0, v1 in (('East wing', 14.95, 25.9, -10.35, 5.9), ('West wing', -42, -31.8, -8.65, 6.3)):
    s, e, n, w = wing(g, u0, u1, v0, v1, 17.6, 0, 2)
    for f in (s, n):
        rows(f, (f.L * .27, f.L * .73), 0, 4, 1.5)
        window(f, f.L / 2, EAVE + .85, 1.5, 1.75, 4)
        window(f, f.L / 2, EAVE + 4.3, .55, 1.3, 2)
        for k in range(1, 9):                                                   # stripes of sandstone in the gable
            z = EAVE + k * .85
            half = (17.6 - z) / 8.1 * f.L / 2 - .5
            hole = 1.8 if z < EAVE + 3 else .8 if EAVE + 4 < z < EAVE + 5.9 else 0
            for a, b in ((f.L / 2 - half, f.L / 2 - hole), (f.L / 2 + hole, f.L / 2 + half)):
                if b - a > .3:
                    f.face(STONE, a, b, z, z + .14, .03)
    if g == 'West wing':
        rows(w, spread(w.L, 4, 2.2))
        rows(e, [w.L - 2.4], 0, 2, .7)
    else:
        rows(w, [3.0], 0, 2, .7)
        for u in (2.2, 4.6):
            rows(e, [u], 0, 2, .7)

C = 'Entrance wing'
s, e, n, w = wing(C, -15.7, -1.44, -8.9, 7.9, 15.4, 0, 0)
m = n.L / 2
for u in (2.6, n.L - 2.6):
    rows(n, [u], .35)
window(n, m, HIGH + .1, 1.75, 2.9, 4)
window(n, m, EAVE - .1, 1.75, 2.3, 4)
for x in (m - 2.15, m + 2.15):
    n.box(STONE, x - .22, x + .22, UP, EAVE + 2.6, 0, .2)
n.box(STONE, m - 2.0, m + 2.0, .1, 4.75, 0, .45)                                # portal
low_arch(n, GLASS, m, 1.05, 2.9, 3.5, .5, .47)
n.box(OAK, m - 1.05, m + 1.05, .6, 2.9, .45, .5)
n.face(WHITE, m - .03, m + .03, .6, 3.9, .52)
n.box(STONE, m - 2.3, m + 2.3, 4.7, 5.0, 0, .65)
for k in range(4):
    n.box(SOCLE, m - 1.8 - .1 * (3 - k), m + 1.8 + .1 * (3 - k), DEEP if not k else .15 * k, .15 * (k + 1), 0, 2.0 - .4 * k)
rows(e, [e.L - 3.0], 0, 2, .8)
rows(w, [3.0], 0, 2, .8)
rows(s, (2.6, m, s.L - 2.6))
window(s, m, EAVE + .6, 1.4, 1.8, 4)

# ---- low annex in the east and the conservatory towards the tram ------------------------------------------------------------------------------------------
A = 'Annex'
a = [P(25.9, -4.15), P(35.1, -4.15), P(35.1, 5.9), P(25.9, 5.9)]
ws = gabled(A, STONE, TILE, a[1:] + a[:1], 6.3, 9.9, .5, .3, edge=EAVES)
for w, n_ in zip(ws, (3, 3, 0, 3)):
    w.face(SOCLE, 0, w.L, DEEP, 0)
    w.box(SOCLE, 0, w.L, 1.0, 1.15, 0, .1)
    for u in spread(w.L, n_) if n_ else ():
        window(w, u, 1.95, .75, 2.4, 2)
window(ws[0], ws[0].L / 2, 6.35, .55, 1.2, 2)
K = 'Conservatory'
low = [P(1, -12.2), P(14.2, -12.2), P(14.2, -8.7), P(1, -8.7)]
f = Wall(K, *low[:2])
f.face(SOCLE, 0, f.L, DEEP, 0)
f.box(SOCLE, 0, f.L, 0, .5, -.2, .05)
f.face(PANE, 0, f.L, .5, 3.2)
for p, q in ((low[1], low[2]), (low[3], low[0])):
    w = Wall(K, p, q)
    w.face(SOCLE, 0, w.L, DEEP, 0)
    w.face(SOCLE, 0, w.L, 0, .5)
    face(K, PANE, w.p(0, .5), w.p(w.L, .5), w.p(w.L, 4.5 if p == low[1] else 3.2), w.p(0, 3.2 if p == low[1] else 4.5))
face(K, PANE, *[(*p, z) for p, z in zip(low, (3.2, 3.2, 4.5, 4.5))])
for k in range(12):
    u = k * f.L / 11
    f.box(STEEL, u - .05, u + .05, .5, 3.2, 0, .08)
    beam(K, STEEL, f.p(u, 3.25, 0), f.p(u, 4.55, -3.5), .09)
for z in (.5, 2.3, 3.2):
    f.box(STEEL, 0, f.L, z - .05, z + .05, 0, .1)
for u, v in ((-24, -3.6), (6, -3.6), (-8.6, -5), (20, -6), (-37, 2)):              # chimneys
    c = V(P(u, v))
    beam('Chimneys', CHIMNEY, (c.x, c.y, 12), (c.x, c.y, 18.6 if abs(u + 8) > 20 else 16.6), .95, .7)
XS = list(range(-100, 101, 20))
ROWS = [[.2, -.2, -.8, -1.4, -2.0, -2.7, -3.3, -3.9, -4.8, -5.9, -7.5], [.8, .5, .1, -.5, -1.1, -1.8, -2.4, -3.0, -3.9, -5.1, -6.6], [1.4, 1.2, .8, .3, -.2, -1.0, -1.6, -2.2, -3.1, -4.2, -5.8],
        [1.8, 1.7, 1.4, 1.0, .4, -.4, -.9, -1.5, -2.4, -3.6, -5.1], [2.0, 2.0, 1.8, 1.3, .7, 0, -.6, -1.1, -2.0, -3.1, -4.6], [2.1, 2.0, 1.8, 1.3, .7, 0, -.5, -1.1, -1.8, -2.9, -4.3],
        [2.1, 1.9, 1.6, 1.1, .6, -.2, -.7, -1.1, -1.8, -2.8, -4.2], [1.9, 1.7, 1.4, .9, .3, -.4, -.9, -1.3, -1.9, -2.8, -4.1], [1.7, 1.5, 1.1, .6, -.1, -.8, -1.3, -1.6, -2.2, -3.1, -4.3],
        [1.3, 1.1, .7, .1, -.6, -1.4, -1.9, -2.3, -2.9, -3.7, -4.8], [.8, .6, .3, -.4, -1.2, -2.1, -2.7, -3.1, -3.8, -4.5, -5.5]]
ZERO = .5                                                                      # the floor level, above the ground at the origin
ROWS = [[z - ZERO for z in r] for r in ROWS]
# The app shapes the slope to meet the track, so foundations end on heights sampled from its own ground.
APP = [[-3.7, -3.8, -3.8, -3.8, -3.8, -3.8, -3.8, -3.9, -3.9, -3.9, -3.9, -4, -4], [-3.4, -3.4, -3.3, -3.3, -3.3, -3.3, -3.3, -3.3, -3.3, -3.4, -3.4, -3.4, -3.5],
        [-2.1, -2.1, -2, -2.1, -2.2, -2.1, -2.2, -2.3, -2.2, -2.4, -2.5, -2.5, -2.6], [-0.5, -0.6, -0.5, -0.6, -0.8, -0.8, -1, -1.2, -1.1, -1.3, -1.5, -1.5, -1.7],
        [1, 0.8, 0.9, 0.6, 0.3, 0.3, 0, -0.3, -0.3, -0.6, -0.9, -0.9, -1.2], [1.8, 1.4, 1.4, 1.1, 0.7, 0.7, 0.2, -0.1, -0.1, -0.4, -0.8, -0.8, -1.1],
        [1.8, 1.5, 1.5, 1.1, 0.7, 0.7, 0.2, -0.1, -0.1, -0.4, -0.8, -0.8, -1.1], [1.7, 1.3, 1.3, 0.9, 0.5, 0.5, 0.1, -0.2, -0.2, -0.5, -0.8, -0.8, -1.1],
        [1.5, 1.1, 1.1, 0.8, 0.4, 0.4, 0, -0.4, -0.4, -0.7, -0.9, -0.9, -1.2]]
settle(list(range(-48, 49, 8)), list(range(-32, 33, 8)), [[z - ZERO for z in r] for r in APP])
finish('merz-akademie', (48.7892972, 9.2100669), 'OSM way 28290420 © OpenStreetMap contributors, ODbL', [
    ('1 Garden front', (*P(-8.6, 62), 4), (*P(-8.6, 0), 6), 32), ('2 Entrance', (*P(-1, 32), 3), (*P(-9, 4), 7), 28), ('3 From the tram', (55, -50, 5), (0, -5, 5), 34),
    ('4 From above', (60, 70, 62), (-2, 2, 3), 34), ('5 East wing', (*P(38, 34), 5), (*P(20, 0), 8), 30), ('6 Yard side', (*P(-30, -48), 14), (*P(-6, -4), 6), 28)],
    ground=(.14, .20, .08), relief=(XS, XS, ROWS))
