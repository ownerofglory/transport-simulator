"""Build the Stuttgart TV tower from published dimensions, OpenStreetMap outlines and photographs."""
import bpy, math
from pathlib import Path
from mathutils import Vector as V

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Fernsehturm Stuttgart'
SCALE = .47  # The reference drawing gives millimetres at 1:470.
batches = {}


def mat(name, color, rough=.8, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m


CONCRETE = mat('Pale tower concrete', (.56, .55, .50), .9)
JOINT = mat('Concrete pour joints', (.44, .43, .39), .9)
WHITE = mat('White aluminium panels', (.80, .82, .82), .35, .2)
SEAM = mat('Panel seams', (.36, .38, .39), .6)
GLASS = mat('Dark basket glazing', (.030, .045, .070), .12, .3)
GLASS2 = mat('Blue reflecting glazing', (.10, .17, .24), .12, .3)
SOFFIT = mat('Black basket underside', (.022, .022, .024), .7)
STEEL = mat('Grey platform steel', (.34, .36, .37), .5, .5)
RED = mat('Signal red antenna steel', (.62, .055, .025), .55, .1)
ANTW = mat('White antenna steel', (.80, .80, .78), .55, .1)
DISH = mat('Radio dishes', (.66, .66, .62), .6)
GLOW = mat('Pavilion glazing', (.16, .22, .24), .15, .1)
ROOF = mat('Pavilion roof', (.40, .41, .40), .9)
RENDER = mat('Pavilion white walls', (.72, .71, .67), .85)


def add(group, material, verts, faces, smooth=False):
    vs, fs, sm = batches.setdefault((group, material), ([], [], []))
    base = len(vs)
    vs.extend(tuple(v) for v in verts)
    fs.extend(tuple(base + i for i in f) for f in faces)
    sm.extend([smooth] * len(faces))


def ring(group, material, z0, r0, z1, r1, n=48, smooth=True, a0=0, a1=None, off=0.0):
    "surface of revolution between two circles; off shifts it outwards"
    a1 = n if a1 is None else a1
    p = lambda i, r, z: ((r + off) * math.cos(2 * math.pi * i / n), (r + off) * math.sin(2 * math.pi * i / n), z)
    for i in range(a0, a1):
        add(group, material, [p(i, r0, z0), p(i + 1, r0, z0), p(i + 1, r1, z1), p(i, r1, z1)], [(0, 1, 2, 3)], smooth)


def beam(group, material, a, b, w, d=None):
    a, b = V(a), V(b)
    axis = (b - a).normalized()
    side = axis.cross(V((0, 0, 1)) if abs(axis.z) < .95 else V((1, 0, 0))).normalized() * w / 2
    up = axis.cross(side).normalized() * (d or w) / 2
    c = [p + s * side + t * up for p in (a, b) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add(group, material, c, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def box(group, material, center, size, yaw=0):
    c, s = math.cos(yaw), math.sin(yaw)
    x, y, z = (v / 2 for v in size)
    vs = [(center[0] + c * u * x - s * v * y, center[1] + s * u * x + c * v * y, center[2] + w * z)
          for w in (-1, 1) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add(group, material, vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


# --- shaft -----------------------------------------------------------------
TOP = 288.5 * SCALE
shaft = lambda z: 2.51 + (5.41 - 2.51) * (1 - z / TOP) ** 1.45
ring('01 Shaft', CONCRETE, -4, 5.6, 0, 5.41)
zs = [TOP * i / 24 for i in range(25)]
for a, b in zip(zs, zs[1:]):
    ring('01 Shaft', CONCRETE, a, shaft(a), b, shaft(b))
for z in zs[1:-1]:
    ring('01 Shaft', JOINT, z - .05, shaft(z), z + .05, shaft(z), off=.012)
for k, z in enumerate((24, 38, 53, 69, 84, 99, 113, 126)):
    for turn in (0, 1):
        a = .7 + turn * math.pi + (k % 2) * .5
        r = shaft(z) + .02
        t = V((-math.sin(a), math.cos(a), 0))
        c = V((r * math.cos(a), r * math.sin(a), z))
        pts = [c + t * (.28 * math.cos(q)) + V((0, 0, .28 * math.sin(q))) for q in (math.pi * i / 5 for i in range(10))]
        add('01 Shaft', SOFFIT, pts, [tuple(range(10))])

# --- basket ----------------------------------------------------------------
Z0 = 292 * SCALE
bands = [(3.95, 'w'), (2.6, 'g'), (3.9, 'w'), (2.6, 'g'), (2.6, 'w'), (3.9, 'g'), (2.6, 'w'), (3.9, 'g'), (3.95, 'w')]
N = 32
radius = lambda z: 7.52 if z > Z0 + 19.55 * SCALE else 6.11 + (7.52 - 6.11) * (z - Z0) / (19.55 * SCALE)
ring('02 Basket', SOFFIT, TOP, 2.45, Z0 - .55, 5.72, N)
ring('02 Basket', SOFFIT, TOP + .55, 4.0, TOP + .62, 4.25, N, off=.02)
ring('02 Basket', WHITE, Z0 - .55, 5.72, Z0, 6.11, N, smooth=False)
z = Z0
for mm, kind in bands:
    h = mm * SCALE
    a, b = z, z + h
    step = b if not a < Z0 + 19.55 * SCALE < b else Z0 + 19.55 * SCALE
    for lo, hi in {(a, step), (step, b)}:
        if hi - lo < .01:
            continue
        if kind == 'w':
            ring('02 Basket', WHITE, lo, radius(lo), hi, radius(hi), N, smooth=False)
        else:
            # Each facet holds one wide pane and two narrow ones, set back behind the white rings.
            for i in range(N):
                p = lambda t, zz: V((radius(zz) * math.cos(2 * math.pi * i / N), radius(zz) * math.sin(2 * math.pi * i / N), zz)).lerp(
                    V((radius(zz) * math.cos(2 * math.pi * (i + 1) / N), radius(zz) * math.sin(2 * math.pi * (i + 1) / N), zz)), t) * 1
                q = lambda t, zz: (p(t, zz).x * .982, p(t, zz).y * .982, zz)
                for t0, t1, m in ((0, .24, GLASS), (.24, .76, GLASS2 if i % 5 in (1, 2) else GLASS), (.76, 1, GLASS)):
                    add('02 Basket', m, [q(t0, lo), q(t1, lo), q(t1, hi), q(t0, hi)], [(0, 1, 2, 3)])
                for t in (0, .24, .76):
                    e = .012 if t else .022
                    add('02 Basket', SOFFIT, [tuple(c * k for c, k in zip(q(t + d, zz), (1.004, 1.004, 1))) for d, zz in ((-e, lo), (e, lo), (e, hi), (-e, hi))], [(0, 1, 2, 3)])
    if kind == 'g':
        for zz, flip in ((a, False), (b, True)):
            r = radius(zz)
            ring('02 Basket', WHITE if not flip else SOFFIT, zz, r if not flip else r * .982, zz + .001, r * .982 if not flip else r, N, smooth=False)
    else:
        for i in range(N):
            ang = 2 * math.pi * i / N
            for d in (0, .24, .76):
                an = 2 * math.pi * (i + d) / N
                k = 1.003 if d == 0 else math.cos(math.pi / N) / math.cos(math.pi / N * (1 - 2 * d)) * 1.003
                t = V((-math.sin(an), math.cos(an), 0)) * (.03 if d == 0 else .018)
                f = lambda zz: V((radius(zz) * k * math.cos(an), radius(zz) * k * math.sin(an), zz))
                add('02 Basket', SEAM, [f(a) - t, f(a) + t, f(b) + t, f(b) - t], [(0, 1, 2, 3)])
    z = b
ZT = z
# Thin external maintenance wires on every facet corner give the basket its fine outline.
for i in range(0, N, 2):
    a = 2 * math.pi * i / N
    c = lambda zz, o: ((radius(zz) + o) * math.cos(a), (radius(zz) + o) * math.sin(a), zz)
    for lo, hi in ((Z0, Z0 + 19.55 * SCALE), (Z0 + 19.55 * SCALE, ZT)):
        beam('02 Basket', SEAM, c(lo, .18), c(hi, .18), .035)
ring('02 Basket', STEEL, ZT, 7.52, ZT + .001, 2.3, N, smooth=False)

# --- viewing platforms, technical storey and beacons -------------------------
ring('03 Platforms', WHITE, ZT, 7.40, ZT + .55, 7.40, N, smooth=False)
for i in range(96):
    a = 2 * math.pi * i / 96
    p = lambda r, zz: (r * math.cos(a), r * math.sin(a), zz)
    beam('03 Platforms', STEEL, p(7.34, ZT + .5), p(7.30, ZT + 2.2), .035)
    if i % 4 == 0:
        beam('03 Platforms', STEEL, p(7.30, ZT + 2.2), p(6.9, ZT + 2.6), .035)
for r, zz in ((7.32, ZT + 1.25), (7.30, ZT + 2.2)):
    ring('03 Platforms', STEEL, zz - .03, r, zz + .03, r, 48)
Z1 = ZT + 2.4 * SCALE
ring('03 Platforms', GLASS, ZT, 3.64, Z1, 3.64, 24, smooth=False)
for i in range(16):
    a = 2 * math.pi * i / 16
    beam('03 Platforms', WHITE, (4.3 * math.cos(a), 4.3 * math.sin(a), ZT), (4.3 * math.cos(a), 4.3 * math.sin(a), Z1), .14)
Z2 = Z1 + 2.6 * SCALE
ring('03 Platforms', SOFFIT, Z1, 3.0, Z1 + .001, 4.7, 32)
ring('03 Platforms', WHITE, Z1, 4.7, Z1 + .35, 4.7, 32)
ring('03 Platforms', STEEL, Z1 + .35, 4.7, Z1 + .351, 2.4, 32)
for i in range(48):
    a = 2 * math.pi * i / 48
    beam('03 Platforms', STEEL, (4.62 * math.cos(a), 4.62 * math.sin(a), Z1 + .3), (4.62 * math.cos(a), 4.62 * math.sin(a), Z2 + .3), .03)
ring('03 Platforms', STEEL, Z2 + .27, 4.62, Z2 + .33, 4.62, 32)
Z3 = ZT + 17 * SCALE
Z4 = ZT + 20 * SCALE
ring('03 Platforms', CONCRETE, Z1, 2.44, Z3, 2.44, 24)
ring('03 Platforms', CONCRETE, Z3, 2.44, Z4, 1.41, 24)
ring('03 Platforms', STEEL, Z4, 1.41, Z4 + .001, 0.01, 24)
for k in range(3):
    a = 2 * math.pi * k / 3 + .4
    zc = Z2 + 6 * SCALE
    box('03 Platforms', STEEL, (3.1 * math.cos(a), 3.1 * math.sin(a), zc), (1.3, 1.4, 1.4), a)
    box('03 Platforms', RED, (3.78 * math.cos(a), 3.78 * math.sin(a), zc), (.1, 1.0, 1.0), a)


def dish(angle, zz, r, reach):
    c = V((math.cos(angle), math.sin(angle), 0))
    t = V((-c.y, c.x, 0))
    p = lambda d, rr, q: c * (reach + d) + t * (rr * math.cos(q)) + V((0, 0, zz + rr * math.sin(q)))
    n = 20
    for (d0, r0), (d1, r1) in (((0, r * .35), (.45, r)), ((.45, r), (.95, r)), ((.95, r), (.9, .01))):
        for i in range(n):
            u, v = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            add('03 Platforms', DISH, [p(d0, r0, u), p(d0, r0, v), p(d1, r1, v), p(d1, r1, u)], [(0, 1, 2, 3)], d1 != .9)
    beam('03 Platforms', STEEL, c * 2.2 + V((0, 0, zz)), c * (reach + .1) + V((0, 0, zz)), .2)


for a, zz, r, reach in ((.2, Z2 + 1.9, 1.05, 3.1), (1.55, Z2 + 2.0, 1.0, 3.1), (2.9, Z2 + 1.8, .8, 3.0), (4.3, Z2 + 1.9, 1.05, 3.1), (5.3, Z2 + 1.4, .55, 3.0)):
    dish(a, zz, r, reach)

# --- antenna -----------------------------------------------------------------
Z5 = Z4 + 66 * SCALE
Z6 = Z5 + 4 * SCALE
Z7 = 217.0
half = lambda zz: .915 if zz <= Z5 else .915 + (.58 - .915) * min(1, (zz - Z5) / (Z6 - Z5))
corner = lambda k, zz: V((half(zz) * (1, -1, -1, 1)[k % 4], half(zz) * (1, 1, -1, -1)[k % 4], zz))
paint = lambda zz: RED if int((zz - Z4) / 7.0) % 2 == 0 else ANTW
sections = 17
for i in range(sections):
    a, b = Z4 + (Z5 - Z4) * i / sections, Z4 + (Z5 - Z4) * (i + 1) / sections
    m = paint((a + b) / 2)
    for k in range(4):
        beam('04 Antenna', m, corner(k, a), corner(k, b), .20)
        beam('04 Antenna', m, corner(k, b), corner(k + 1, b), .10)
        beam('04 Antenna', m, corner(k, a), corner(k + 1, b), .085)
        beam('04 Antenna', m, corner(k + 1, a), corner(k, b), .085)
    beam('04 Antenna', STEEL, (0, 0, a), (0, 0, b), .32)
for k in range(4):
    beam('04 Antenna', paint(Z5 + .5), corner(k, Z5), corner(k, Z6), .20)
steps = 12
for i in range(steps):
    a, b = Z6 + (Z7 - Z6) * i / steps, Z6 + (Z7 - Z6) * (i + 1) / steps
    m = paint((a + b) / 2)
    for k in range(4):
        beam('04 Antenna', m, corner(k, a), corner(k, b), .15)
        beam('04 Antenna', m, corner(k, b), corner(k + 1, b), .09)
    # Panels of the upper transmitting antennas on all four sides.
    for q in range(4):
        n = V((math.cos(q * math.pi / 2), math.sin(q * math.pi / 2), 0))
        box('04 Antenna', m, n * .60 + V((0, 0, (a + b) / 2)), (.14, .84, (b - a) * .62), q * math.pi / 2)
for zz, L in ((Z4 + 5, 1.5), (Z4 + 9, 1.3), (Z4 + 14, 1.5), (Z4 + 20, 1.2), (Z4 + 26, 1.3)):
    for q in range(4):
        n = V((math.cos(q * math.pi / 2), math.sin(q * math.pi / 2), 0))
        t = V((-n.y, n.x, 0))
        beam('04 Antenna', STEEL, n * .9 + V((0, 0, zz)), n * (.9 + L) + V((0, 0, zz)), .06)
        for j in (.5, .8, 1):
            beam('04 Antenna', STEEL, n * (.9 + L * j) - t * .5 + V((0, 0, zz)), n * (.9 + L * j) + t * .5 + V((0, 0, zz)), .04)
beam('04 Antenna', STEEL, (0, 0, Z7), (0, 0, Z7 + .9), .06)

# --- entrance pavilions (OSM way 203951634) ------------------------------------
outline = [(-5.5, -.8), (-10.2, -1.2), (-10.1, -2.9), (-21.9, -4.8), (-23.0, -7.9), (-25.3, -8.6), (-33.8, -9.3), (-34.5, -4.0), (-42.7, -5.0), (-44.3, 7.4),
           (-36.3, 8.2), (-37.7, 15.9), (-27.0, 17.5), (-25.8, 10.4), (-12.2, 12.0), (-5.3, 14.5), (-10.5, 29.0), (-3.1, 32.1), (1.8, 18.9), (20.9, 31.8),
           (18.6, 35.2), (38.5, 48.9), (47.2, 36.1), (1.5, 5.0), (-3.1, 4.3)]
outline = outline[::-1]
area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
if area < 0:
    outline = outline[::-1]
from mathutils.geometry import tessellate_polygon
H = 3.5
tri = tessellate_polygon([[V((*p, 0)) for p in outline]])
up = [t if (V(outline[t[1]]) - V(outline[t[0]])).cross(V(outline[t[2]]) - V(outline[t[0]])) > 0 else t[::-1] for t in tri]
add('05 Pavilions', ROOF, [(*p, H + .35) for p in outline], up)
for a, b in zip(outline, outline[1:] + outline[:1]):
    a, b = V(a), V(b)
    L = (b - a).length
    d = (b - a) / L
    n = V((d.y, -d.x))
    P = lambda u, zz, o=0: (*(a + d * u + n * o), zz)
    add('05 Pavilions', RENDER, [P(-.3, H, .3), P(L + .3, H, .3), P(L + .3, H + .4, .3), P(-.3, H + .4, .3)], [(0, 1, 2, 3)])
    add('05 Pavilions', RENDER, [P(-.3, H, .3), P(-.3, H, -.2), P(L + .3, H, -.2), P(L + .3, H, .3)], [(0, 1, 2, 3)])
    add('05 Pavilions', ROOF, [P(-.3, H + .4, .3), P(L + .3, H + .4, .3), P(L + .3, H + .35, -.2), P(-.3, H + .35, -.2)], [(0, 1, 2, 3)])
    add('05 Pavilions', RENDER, [P(0, -2), P(L, -2), P(L, .55), P(0, .55)], [(0, 1, 2, 3)])
    k = max(1, round(L / 1.9))
    for i in range(k):
        u, v = L * i / k, L * (i + 1) / k
        add('05 Pavilions', GLOW if (i * 7 + int(L * 3)) % 4 else RENDER, [P(u, .55), P(v, .55), P(v, H), P(u, H)], [(0, 1, 2, 3)])
        add('05 Pavilions', SEAM, [P(u - .05, .55, .03), P(u + .05, .55, .03), P(u + .05, H, .03), P(u - .05, H, .03)], [(0, 1, 2, 3)])

# --- objects, cameras and light ------------------------------------------------
for (group, material), (vs, fs, sm) in batches.items():
    collection = bpy.data.collections.get(group) or bpy.data.collections.new(group)
    if group not in scene.collection.children:
        scene.collection.children.link(collection)
    mesh = bpy.data.meshes.new(material.name)
    mesh.from_pydata(vs, [], fs)
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', sm)
    mesh.validate()
    collection.objects.link(bpy.data.objects.new(group[3:] + ' · ' + material.name, mesh))
print('TRIS', sum(len(p.vertices) - 2 for o in scene.objects for p in o.data.polygons), 'top', max(v.co.z for o in scene.objects for v in o.data.vertices))
scene['origin'] = '48.7557623, 9.1901682; x east, y north, z = 0 at the foot of the tower'
scene['source'] = 'Outlines © OpenStreetMap contributors (ODbL); heights from published dimensions'
stage = bpy.data.collections.new('Presentation only')
scene.collection.children.link(stage)
ground = bpy.data.meshes.new('Ground')
ground.from_pydata([(-900, -900, -.02), (900, -900, -.02), (900, 900, -.02), (-900, 900, -.02)], [], [(0, 1, 2, 3)])
ground.materials.append(mat('Presentation ground', (.13, .17, .08), 1))
stage.objects.link(bpy.data.objects.new('Ground', ground))
for name, loc, target, lens in (('1 Whole tower', (150, -260, 40), (0, 0, 108), 44), ('2 Basket', (22, -46, 122), (0, 0, 148), 50),
                                ('3 Foot of the tower', (52, -48, 9), (-4, 6, 13), 28), ('4 Antenna', (30, -50, 178), (0, 0, 184), 38)):
    data = bpy.data.cameras.new(name)
    data.lens, data.clip_end = lens, 3000
    cam = bpy.data.objects.new(name, data)
    cam.location = loc
    cam.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    stage.objects.link(cam)
    scene.camera = scene.camera or cam
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy, sun.data.angle = 3.4, .01
sun.rotation_euler = (math.radians(52), 0, math.radians(38))
stage.objects.link(sun)
scene.world = bpy.data.worlds.new('Sky')
scene.world.use_nodes = True
background = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
background.inputs['Color'].default_value = (.36, .55, .85, 1)
background.inputs['Strength'].default_value = .75
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.view_settings.view_transform = 'AgX'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'blender/buildings/fernsehturm.blend'), compress=True)
