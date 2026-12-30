"""Police operation around the stranded estate: patrol car, two officers and cones.

Silver, blue and neon yellow like patrol cars in Baden-Württemberg, but without coat of arms, badge or number.
The people are invented. The patrol car's origin lies between its axles, front towards -Y (glTF +Z).
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parent))
from easter_egg_stage import Stage, load, triangles

estate = load('build-tunnel-estate')
people = load('build-people-kit')
people.C.update(hivis=(.50, .78, .015), uniform=(.012, .020, .050))


def text_triangles(text, size, spacing=1.05):
    "flat triangles of a line of text, centred on 0, 0"
    c = bpy.data.curves.new(text, 'FONT')
    c.body, c.size, c.space_character, c.resolution_u, c.offset = text, size, spacing, 2, size * .022
    c.align_x = c.align_y = 'CENTER'
    o = bpy.data.objects.new(text, c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.calc_loop_triangles()
    tris = [[tuple(me.vertices[i].co[:2]) for i in t.vertices] for t in me.loop_triangles]
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    return tris


def lettering(car, m, view, text, size, place, off=.013):
    for t in text_triangles(text, size):
        car.sheet(m, view, [place(x, y) for x, y in t], off)


def patrol_car(stage, at=(0, 0)):
    kit = load('build-german-road-vehicles')
    M = kit.materials()
    M['band'] = M['plate']
    M['blue'] = kit.mat('Police blue', (.006, .055, .27), .1, .3, 0, .6)
    M['neon'] = kit.mat('Police neon yellow', (.56, .86, .02), 0, .4, .25)
    M['white'] = kit.mat('Police lettering', (.86, .88, .88), 0, .4)
    M['flash'] = kit.mat('Blue lights (flashing)', (.01, .10, 1), 0, .15, 9)
    M['head'] = kit.mat('Dipped headlamps', (.95, .95, .86), 0, .12, 4)
    estate.own_face(kit)
    Plain = kit.Vehicle.__mro__[1]
    car = kit.estate_a(M)
    car.name = 'Patrol car'
    estate.slim_grille(car, Plain)
    # waistband on both flanks, neon edge below it; the wheel arches cut through on their own
    car.patch('blue', 'S', [(-2.22, .585), (2.02, .575), (1.86, .775), (-2.24, .835)], .0055)
    car.patch('neon', 'S', [(-2.20, .520), (2.05, .515), (2.02, .566), (-2.22, .576)], .0055)
    car.patch('blue', 'T', [(-.36, 1.36), (.36, 1.36), (.31, 2.06), (-.31, 2.06)], .006, mirror=False)
    for g in (1, -1):
        car.patch('neon', 'T', sorted_strip(g), .006, mirror=False)
    car.patch('blue', 'R', [(-.40, .815), (.40, .815), (.40, .925), (-.40, .925)], .006, mirror=False)
    lettering(car, 'white', 'S', 'POLIZEI', .20, lambda x, y: (-.17 + x, .688 + y))
    lettering(car, 'white', 'L', 'POLIZEI', .20, lambda x, y: (-.17 - x, .688 + y))
    lettering(car, 'white', 'T', 'POLIZEI', .165, lambda x, y: (-x, 1.70 - y))
    lettering(car, 'white', 'R', 'POLIZEI', .105, lambda x, y: (x, .870 + y))
    # roof beam: lamps left and right, a dark box between them
    car.box('trim', -.50, .50, -.40, -.22, 1.415, 1.470, .012)
    car.box('gloss', -.17, .17, -.41, -.21, 1.470, 1.550, .02)
    for g in (1, -1):
        car.box('flash', *sorted((g * .175, g * .55)), -.41, -.21, 1.470, 1.550, .025)
        car.patch('flash', 'F', [(g * .10, .612), (g * .20, .612), (g * .20, .646), (g * .10, .646)], .018, mirror=False)
    root = car.build(kit.mat('Police silver', (.60, .62, .63), .45, .28, 0, .8), (*at, 0), stage.collection('Patrol car'), 'police estate')
    root['flashing'] = 'Patrol car · flash'
    return root


def sorted_strip(g):
    p = [(g * .385, 1.36), (g * .425, 1.36), (g * .375, 2.03), (g * .335, 2.03)]
    return p if g > 0 else p[::-1]


def on_the_back(arm, text, size, z, material, col):
    "lettering laid onto the back of a jacket"
    bpy.context.view_layer.update()
    jacket = next(o for o in arm.children if 'jacket' in o.name.lower())
    dg = bpy.context.evaluated_depsgraph_get()
    ev = jacket.evaluated_get(dg)
    to, back = ev.matrix_world.inverted(), ev.matrix_world
    vs, fs = [], []
    for t in text_triangles(text, size):
        q = []
        for x, y in t:
            hit, p, n, _ = ev.ray_cast(V((-x, 1, z + y)), V((0, -1, 0)))
            q.append(back @ (p + V((0, .005, 0))) if hit else None)
        if None not in q:
            fs.append(tuple(range(len(vs), len(vs) + 3)))
            vs += q
    me = bpy.data.meshes.new(arm.name + ' · Lettering')
    me.from_pydata(vs, [], fs)
    me.materials.append(material)
    o = bpy.data.objects.new(me.name, me)
    col.objects.link(o)
    o.parent, o.matrix_parent_inverse = arm, arm.matrix_world.inverted()


def officers(stage, spots):
    col = stage.collection('Police officers')
    white = people.mat('Reflective lettering', (.80, .82, .82), .4, tint=False)
    navy = people.mat('Dark lettering', (.012, .020, .050), .6, tint=False)
    a = people.person('Officer A', 'f', 'f_adult2', 'ponytail', ['shirt', 'bomber', 'chinos', 'boots'], dict(skin='fair', haircol='blond', iris='blue', Top='sky', Outer='uniform', Bottom='uniform', Shoe='black', Headwear='uniform'), 'hold', *spots[0], 0, 1.0, ['hat:cap'], None, col)
    b = people.person('Officer B', 'm', 'm_adult2', 'crop', ['shirt', 'bomber', 'chinos', 'boots'], dict(skin='tan', haircol='dark', iris='brown', Top='sky', Outer='hivis', Bottom='uniform', Shoe='black', Headwear='uniform', Bag='black'), 'phone', *spots[1], .1, 1.03, ['hat:cap', 'phone'], None, col)
    on_the_back(a, 'POLIZEI', .082, 1.235, white, col)
    on_the_back(b, 'POLIZEI', .090, 1.33, navy, col)


def cones(stage, spots):
    col = stage.collection('Traffic cones')
    m = load('build-german-road-vehicles').mat
    red, white, foot = m('Cone red', (.70, .055, .012), 0, .55), m('Cone reflective white', (.85, .86, .86), 0, .35), m('Cone foot', (.03, .03, .032), 0, .9)
    prof = [(0, .20, 2), (.03, .19, 2), (.031, .125, 0), (.16, .098, 1), (.26, .077, 0), (.36, .056, 1), (.44, .040, 0), (.52, .022, 0)]
    n, vs, fs, mi = 14, [], [], []
    for z, r, _ in prof:
        vs += [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for j in range(n)]
    for i, (_, _, k) in enumerate(prof[:-1]):
        for j in range(n):
            fs.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
            mi.append(2 if i == 1 else k)
    fs.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
    mi.append(0)
    me = bpy.data.meshes.new('Traffic cone')
    me.from_pydata(vs, [], fs)
    for x in (red, white, foot):
        me.materials.append(x)
    me.polygons.foreach_set('material_index', mi)
    for i, p in enumerate(spots):
        o = bpy.data.objects.new(f'Traffic cone {i + 1}', me)
        o.location = p
        col.objects.link(o)


if __name__ in ('__main__', 'egg'):
    with Stage('Police operation') as stage:
        estate.build(stage)
        patrol_car(stage, (0, 9.2))
        officers(stage, [((1.75, 2.9), math.radians(-35)), ((-1.45, 4.6), math.radians(20))])
        cones(stage, [(-.9, -4.2, -.13), (.35, -4.8, -.13), (1.5, -4.2, -.13), (1.85, -1.2, -.13)])
        for o in stage.scene.objects:  # the officers stand on the sleepers
            if o.name.startswith('Officer') and not o.parent:
                o.location.z -= .13
        estate.tunnel(stage)
        stage.studio([('police 1 driver view', (3.7, -13, 2.3), (.9, 3, .8), 36), ('police 2 patrol car', (3.6, 3.6, 1.7), (.1, 8.9, .75), 34), ('police 3 patrol car side', (5.6, 9.6, 1.5), (0, 9.2, .75), 28), ('police 4 from behind', (3.4, 17, 2.2), (.4, 5, .8), 34)],
                     sky=(.3, .4, .6), strength=.03, lights=[((1.8, -3, 4.8), 110, 2.5, (0, 0, 0)), ((1.8, 6, 4.8), 160, 3, (0, 7, 0)), ((3.5, 13, 4.8), 110, 2.5, (0, 10, 0))])
        print('triangles', triangles(stage.scene))
