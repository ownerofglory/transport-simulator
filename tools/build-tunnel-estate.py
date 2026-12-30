"""The estate car that took a wrong turn at Olgaeck: silver-grey, hazard lights on, four flat tyres.

No badge and no readable number plate. Origin between the axles on the running surface, front towards -Y (glTF +Z).
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from easter_egg_stage import Stage, load, triangles

FLAT = .062  # how far a tyre without air lets the rim sink


def flat_tyres(root):
    done = {}
    for o in root.children:
        if ' · Wheel' not in o.name:
            continue
        key = o.data
        if key not in done:
            me = done[key] = key.copy()
            R = max(v.co.z for v in me.vertices)
            for v in me.vertices:
                if v.co.z < -(R - FLAT) + .10 and math.hypot(v.co.y, v.co.z) > R * .72:
                    sag = min(1, (-(R - FLAT) + .10 - v.co.z) / .10)
                    v.co.x *= 1 + .20 * sag
                    v.co.y *= 1 + .10 * sag
                v.co.z = max(v.co.z, -(R - FLAT))
        o.data = done[key]


def own_face(kit):
    "the kit's estate with a slim grille between the lamps instead of the tall one"
    class Estate(kit.Vehicle):
        def patch(self, m, view, poly, *a, **k):
            if view == 'F' and min(p[0] for p in poly) < -.3 and max(p[1] for p in poly) < .8:
                return
            super().patch(m, view, poly, *a, **k)

        def line(self, m, view, pts, *a, **k):
            if view == 'F' and min(p[0] for p in pts) < 0:
                return
            super().line(m, view, pts, *a, **k)

        def plate(self, end, z, *a):
            super().plate(end, .47 if end > 0 else z, *a)

    kit.Vehicle = Estate
    return kit.Vehicle


def slim_grille(car, Plain):
    slim = [(-.44, .588), (.44, .588), (.445, .668), (-.445, .668)]
    Plain.patch(car, 'gloss', 'F', slim, .006, 0, True, r=.015)
    for z in (.606, .628, .650):
        Plain.line(car, 'metal', 'F', [(-.43, z), (.43, z)], .009, .012)
    Plain.patch(car, 'gloss', 'F', [(-.50, .27), (.50, .27), (.46, .375), (-.46, .375)], .006, 0, True, r=.03)
    for z in (.305, .34):
        Plain.line(car, 'trim', 'F', [(-.45, z), (.45, z)], .010, .010)
    Plain.line(car, 'metal', 'F', [(-.56, .252), (.56, .252)], .012, .008)


def build(stage, at=(0, 0)):
    kit = load('build-german-road-vehicles')
    Plain = kit.Vehicle
    own_face(kit)
    M = kit.materials()
    M['amber'] = kit.mat('Hazard lights (blinking)', (1, .19, .004), 0, .25, 2.6)
    M['head'] = kit.mat('Dipped headlamps', (.95, .95, .86), 0, .12, 4)
    M['tail'] = kit.mat('Lit tail lamps', (.75, .008, .010), 0, .2, 1.1)
    M['band'] = M['plate']  # nothing on the plate, not even a country
    car = kit.estate_a(M)
    car.name = 'Tunnel estate'
    slim_grille(car, Plain)
    car.patch('amber', 'F', [(.735, .598), (.858, .628), (.862, .668), (.735, .645)], .015, r=.012)
    car.patch('amber', 'R', [(.50, .762), (.70, .752), (.70, .790), (.50, .792)], .0165, r=.010)
    car.patch('amber', 'S', [(1.02, .742), (1.13, .732), (1.13, .756), (1.02, .764)], .008, r=.008)
    paint = kit.mat('Silver-grey paint', (.36, .385, .41), .55, .30, 0, .8)
    col = stage.collection('Tunnel estate car')
    root = car.build(paint, (*at, -FLAT), col, 'estate with hazard lights and flat tyres')
    flat_tyres(root)
    root['blinking'] = 'Tunnel estate · Indicators'


def tunnel(stage):
    "a piece of tunnel for the pictures; the app has its own"
    m = load('build-german-road-vehicles').mat
    c = stage.collection('Presentation only · tunnel')
    def box(name, x0, x1, y0, y1, z0, z1, material):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        me.materials.append(material)
        c.objects.link(bpy.data.objects.new(name, me))
    concrete, bed = m('Stage concrete', (.22, .215, .20), 0, .95), m('Stage track bed', (.085, .08, .075), 0, 1)
    rail, lamp = m('Stage rail', (.36, .33, .30), .9, .35), m('Stage tube light', (1, .95, .82), 0, .5, 14)
    box('Bed', -2.4, 6.1, -30, 40, -.42, -.16, bed)
    for x in (0, 3.7):
        for y in range(-30, 40):
            box('Sleeper', x - 1.25, x + 1.25, y * .7 - .13, y * .7 + .13, -.20, -.13, concrete)
        for g in (-.7175, .7175):
            box('Rail', x + g - .035, x + g + .035, -30, 40, -.14, .0, rail)
    box('Wall', -2.8, -2.4, -30, 40, -.4, 5, concrete)
    box('Wall', 6.1, 6.5, -30, 40, -.4, 5, concrete)
    box('Roof', -2.8, 6.5, -30, 40, 5, 5.3, concrete)
    for y in range(-24, 40, 8):
        box('Tube', -2.38, -2.30, y - .7, y + .7, 3.2, 3.28, lamp)
        box('Tube', 6.02, 6.10, y - .7, y + .7, 3.2, 3.28, lamp)


if __name__ in ('__main__', 'egg'):
    with Stage('Tunnel estate') as stage:
        build(stage)
        tunnel(stage)
        stage.studio([('car 1 driver view', (3.7, -15, 2.3), (.9, 0, .7), 40), ('car 2 front', (2.6, -5.2, 1.6), (0, -.2, .55), 38), ('car 3 behind', (2.9, 5.4, 1.7), (0, .2, .6), 38)],
                     sky=(.3, .4, .6), strength=.03, lights=[((1.8, -3.5, 4.8), 90, 2.5, (0, 0, 0)), ((1.8, 4.5, 4.8), 90, 2.5, (0, 0, 0))])
        print('triangles', triangles(stage.scene))
