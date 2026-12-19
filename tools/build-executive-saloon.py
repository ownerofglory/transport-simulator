"""Build the editable executive saloon and its studio preview in Blender.

From the repo root: Blender -b --python-exit-code 1 --python tools/build-executive-saloon.py
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def collection(name):
    result = bpy.data.collections.new(name)
    scene.collection.children.link(result)
    return result


asset = collection('Executive saloon')
studio = collection('Preview studio')


def material(name, rgb, roughness, metallic=0, coat=0, emission=0):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*rgb, 1)
    result.use_nodes = True
    shader = next(node for node in result.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = result.diffuse_color
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Coat Weight'].default_value = coat
    shader.inputs['Coat Roughness'].default_value = .17
    if emission:
        shader.inputs['Emission Color'].default_value = result.diffuse_color
        shader.inputs['Emission Strength'].default_value = emission
    return result


paint = material('Body paint | sage metallic', (.082, .198, .168), .28, .52, .45)
black = material('Black polymer', (.016, .019, .021), .37)
rubber = material('Tyre rubber', (.021, .023, .024), .53)
dark = material('Grille mesh', (.009, .011, .013), .34, .27)
chrome = material('Polished alloy', (.60, .65, .66), .2, .88)
alloy = material('Machined wheel faces', (.43, .46, .48), .25, .75)
rotor = material('Brake disc', (.14, .15, .16), .46, .7)
leather = material('Light stone leather', (.61, .52, .39), .67)
led = material('LED guides', (.74, .88, 1), .20, emission=.6)
optic = material('Projector optics', (.29, .45, .55), .18, .56, .28)
red = material('Tail light lens', (.42, .009, .021), .21, .22, .4)
red_led = material('Tail light guide', (.64, .014, .026), .32, emission=.35)
plate = material('Plain number plate', (.68, .69, .66), .45)
glass = material('Smoked automotive glass', (.055, .11, .13), .13, .18, .4)
nodes = glass.node_tree.nodes
links = glass.node_tree.links
shader = next(node for node in nodes if node.type == 'BSDF_PRINCIPLED')
output = next(node for node in nodes if node.type == 'OUTPUT_MATERIAL')
transparent = nodes.new('ShaderNodeBsdfTransparent')
transparent.inputs[0].default_value = (.77, .87, .87, 1)
mix = nodes.new('ShaderNodeMixShader')
edge = nodes.new('ShaderNodeLayerWeight')
ramp = nodes.new('ShaderNodeMapRange')
ramp.inputs['To Min'].default_value = .12
ramp.inputs['To Max'].default_value = .76
links.new(edge.outputs['Facing'], ramp.inputs['Value'])
links.new(ramp.outputs[0], mix.inputs[0])
links.new(transparent.outputs[0], mix.inputs[1])
links.new(shader.outputs[0], mix.inputs[2])
links.new(mix.outputs[0], output.inputs['Surface'])


def empty(name, at=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    asset.objects.link(obj)
    obj.parent = parent
    obj.location = at
    return obj


root = empty('Executive saloon | +X forward')
root['recolour'] = 'Body paint | sage metallic'
root['wheel_axis'] = 'Local Y'
asset.asset_mark()


def mesh(name, vertices, faces, mat, parent=root, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    asset.objects.link(obj)
    obj.parent = parent
    data.materials.append(mat)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    return obj


def grid(name, rows, mat, parent=root, reverse=False):
    n = len(rows[0])
    faces = []
    for row in range(len(rows) - 1):
        for col in range(n - 1):
            a = row * n + col
            face = (a, a + 1, a + 1 + n, a + n)
            faces.append(face[::-1] if reverse else face)
    return mesh(name, [p for row in rows for p in row], faces, mat, parent, smooth=True)


def tube(name, paths, radius, mat, parent=root):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    for points in paths:
        spline = curve.splines.new('POLY')
        spline.points.add(len(points) - 1)
        for point, co in zip(spline.points, points):
            point.co = (*co, 1)
    obj = bpy.data.objects.new(name, curve)
    asset.objects.link(obj)
    obj.parent = parent
    curve.materials.append(mat)
    return obj


def rounded(name, at, size, radius, mat, parent=root):
    vertices = [(at[0]+x*size[0]/2, at[1]+y*size[1]/2, at[2]+z*size[2]/2)
                for x, y, z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    obj = mesh(name, vertices, [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)], mat, parent)
    bevel = obj.modifiers.new('Corner radius', 'BEVEL')
    bevel.width = radius
    bevel.segments = 4
    obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def sample(start, end, steps):
    return [start + (end - start) * i / steps for i in range(steps + 1)]


def profile(rows, x, column):
    """Monotone cubic interpolation through the measured stations."""
    i = next((i for i in range(len(rows)-1) if x <= rows[i+1][0]), len(rows)-2)
    a, b = rows[i], rows[i+1]
    dx = b[0] - a[0]
    rise = (b[column] - a[column]) / dx
    slopes = []
    for u, v in ((i-1, i), (i+1, i+2)):
        if u < 0 or v == len(rows):
            slopes.append(rise)
        else:
            near = (rows[v][column]-rows[u][column])/(rows[v][0]-rows[u][0])
            slopes.append(2*near*rise/(near+rise) if near*rise > 0 else 0)
    t = min(1, max(0, (x-a[0])/dx))
    return (a[column]*(1+2*t)*(1-t)**2 + b[column]*t*t*(3-2*t)
            + dx*t*(1-t)*(slopes[0]*(1-t)-slopes[1]*t))


# Longitude, shoulder half width, and shoulder height.
body_stations = [
    (-2.46,.870,.800),(-2.27,.902,.859),(-1.92,.932,.918),(-1.47,.949,.951),
    (-.80,.925,.984),(-.28,.918,.988),(.35,.927,.981),(.89,.950,.967),
    (1.43,.963,.923),(1.83,.946,.876),(2.15,.924,.837),(2.43,.885,.812),
]
axles = (-1.46, 1.43)
wheel_z = .350
sill_z = .217
arch_width = .413
start, end = body_stations[0][0], body_stations[-1][0]


def shoulder(x):
    return profile(body_stations, x, 1), profile(body_stations, x, 2)


bumper_section = [(0,-.091),(.17,-.021),(.38,.035),(.61,.052),(.81,.048),(.92,.032),(1,0)]


def skin_x(x, y, z):
    nose = max(0, (x - 1.85)/(end - 1.85))**2
    tail = max(0, (-2.0 - x)/(-2.0 - start))**2
    width, top = shoulder(x)
    crown = top + .046*max(0,1-(y/width)**2)
    bulge = profile(bumper_section, (z-sill_z)/(crown-sill_z), 1)
    return x + nose*(bulge-.225*(abs(y)/.9)**3) + .162*tail*(abs(y)/.9)**3


def width_at(x, height_fraction):
    width, _ = shoulder(x)
    return width * profile(side_section, height_fraction, 1)


side_section = [(0,.888),(.13,.96),(.29,.978),(.48,.981),(.70,1.008),(.89,1.015),(1,1)]
x_samples = set(sample(start, end, 116))
for x in axles:
    x_samples.update(x - arch_width*math.cos(t) for t in sample(0, math.pi, 40))
xs = sorted({round(x, 6) for x in x_samples})


def arch(x):
    ratio = min(abs(x-center)/arch_width for center in axles)
    return sill_z + .532*math.sqrt(max(0., 1-ratio*ratio))


def side_point(x, z, sign, offset=0):
    t = (z - sill_z) / (shoulder(x)[1] - sill_z)
    y = width_at(x, t)*sign
    return skin_x(x, y, z), y + offset*sign, z


for sign in (-1, 1):
    grid('Sculpted side and fender', [[side_point(x, z, sign) for z in sample(arch(x), shoulder(x)[1], 13)]
                                       for x in xs], paint, reverse=sign == -1)
    lip = [side_point(x, arch(x), sign) for x in xs]
    grid('Return inside wheel openings', [[p, (p[0], p[1] - sign*.11, p[2]-.021)] for p in lip], black)
    tube('Sill brightwork', [[side_point(x, .263, sign, .004) for x in sample(-1.0, .98, 36)]], .008, chrome)

def deck_point(x, across):
    width, top = shoulder(x)
    y = width*across
    crown = .046 + .014*math.exp(-((x-1.42)/.40)**2)
    power_line = .014*math.exp(-((abs(across)-.63)/.09)**2-((x-1.46)/.51)**4)
    z = top+crown*(1-across*across)+power_line
    return skin_x(x, y, z), y, z


grid('Crowned hood and rear deck', [[deck_point(x,t) for t in sample(-1,1,44)] for x in xs], paint, reverse=True)
for sign in (-1, 1):
    tube('Hood shut line', [[point[:2]+(point[2]+.002,) for point in
                            (deck_point(x,sign*(.78-.05*(x-1.08))) for x in sample(1.08, 2.34, 36))]], .0025, dark)
rounded('Underbody', (0,0,.235), (4.38,1.44,.15), .055, black)


def cap_point(front, y, z, offset=0):
    x = end if front else start
    return skin_x(x, y, z) + (1 if front else -1)*offset, y, z


for front in (True, False):
    x = end if front else start
    width, top = shoulder(x)
    grid('Front bumper' if front else 'Rear bumper', [[
        cap_point(front, t*width_at(x, (z-sill_z)/(top-sill_z)),
                  z+max(0,(z-.64)/(top-.64))*.046*(1-t*t))
        for t in sample(-1,1,40)] for z in sample(sill_z,top,18)], paint, reverse=not front)


def loop(points):
    """Sample a closed curve through a small perimeter of styling points."""
    result = []
    for i, a in enumerate(points):
        b = points[(i+1) % len(points)]
        prev, after = points[i-1], points[(i+2) % len(points)]
        for t in sample(0,1,6)[:-1]:
            result.append(tuple(.5*((2*p)+(-m+q)*t+(2*m-5*p+4*q-n)*t*t
                                   +(-m+3*p-3*q+n)*t**3) for m,p,q,n in zip(prev,a,b,after)))
    return result + [result[0]]


def fascia(name, points, front, depth, mat):
    outline = loop(points)
    centre = tuple(sum(p[i] for p in points)/len(points) for i in (0,1))
    # Radial tessellation keeps the applique curved with the bumper.
    grid(name, [[cap_point(front, centre[0]+(y-centre[0])*r, centre[1]+(z-centre[1])*r, depth)
                 for y,z in outline] for r in sample(.001,1,8)], mat)
    mesh(name+' centre', [cap_point(front, *centre, depth)] +
         [cap_point(front, centre[0]+(y-centre[0])*.001, centre[1]+(z-centre[1])*.001, depth)
          for y,z in outline], [(0,i+1,i+2) for i in range(len(outline)-1)], mat)
    return outline


grille = [(-.44,.765),(0,.788),(.44,.765),(.505,.678),(.404,.526),(.214,.474),
          (0,.468),(-.214,.474),(-.404,.526),(-.505,.678)]
outline = fascia('Sculpted dark grille', grille, True, .009, dark)
tube('Polished grille surround', [[cap_point(True,y,z,.015) for y,z in outline]], .013, chrome)
dots, dot_faces = [], []
for row, cols in enumerate((8, 11, 12, 14, 14, 14, 12)):
    z = .503 + row*.036
    for col in range(-cols, cols+1):
        y = col*.03 + (row%2)*.015
        if y*y+(z-.633)**2 < .100**2:
            continue
        i = len(dots)
        dots.extend(cap_point(True,y+.004*math.cos(t),z+.004*math.sin(t),.012)
                    for t in sample(0,math.tau,6)[:-1])
        dot_faces.append(tuple(range(i,i+6)))
mesh('Grille studs', dots, dot_faces, alloy)
badge = [cap_point(True,.077*math.cos(t),.633+.077*math.sin(t),.027)
         for t in sample(0,math.tau,64)]
tube('Plain circular badge', [badge], .008, chrome)
mesh('Unmarked badge face', badge[:-1], [tuple(range(64))], dark)

fascia('Lower centre intake', [(-.49,.292),(-.42,.352),(.42,.352),(.49,.292),(.36,.245),(-.36,.245)], True, .008, dark)
rounded('Unmarked front plate', (2.483,0,.390), (.025,.49,.114), .01, plate)
for sign in (-1,1):
    lights = [(sign*y,z) for y,z in [(.495,.745),(.626,.785),(.822,.787),(.873,.763),(.833,.715),
                                     (.712,.687),(.581,.688)]]
    fascia('Swept headlight housing', lights, True, .013, dark)
    tube('Headlight daytime running light', [[cap_point(True,sign*y,z,.020) for y,z in
         [(.533,.741),(.587,.756),(.64,.766),(.71,.775),(.769,.778),(.839,.775),(.852,.762)]]], .011, led)
    for y,z in ((.644,.728),(.721,.737)):
        fascia('Headlight projector', [(sign*(y+a),z+b) for a,b in
               [(-.028,-.013),(-.028,.012),(.021,.014),(.033,-.006),(.015,-.017)]], True,.020,optic)
    fascia('Outer air inlet', [(sign*y,z) for y,z in [(.60,.326),(.624,.411),(.721,.463),(.810,.452),(.849,.398),(.80,.336),(.704,.304)]], True,.009,dark)
    tube('Air inlet ribs', [[cap_point(True,sign*y,z,.013) for y in sample(.668,.797,8)]
                          for z in (.353,.377,.401)], .004, black)
    fascia('Rear tail lamp', [(sign*y,z) for y,z in [(.285,.744),(.54,.764),(.779,.787),(.849,.748),(.777,.681),(.513,.690),(.354,.698)]], False,.012,red)
    tube('Tail lamp guide', [[cap_point(False,sign*y,z,.018) for y,z in
         [(.33,.728),(.51,.731),(.69,.748),(.815,.754),(.83,.739)]]], .008, red_led)
rounded('Unmarked rear plate', (-2.467,0,.535), (.026,.49,.114), .01, plate)

# Cabin coordinates trace each window edge so the trim sits directly on the glass.
roofline = [(-1.06,.619,1.367),(-.80,.674,1.445),(-.52,.679,1.478),(-.16,.676,1.489),
            (.12,.673,1.479),(.37,.663,1.432)]
roof_x0, roof_x1 = roofline[0][0], roofline[-1][0]
grid('Painted roof', [[(x,u*profile(roofline,x,1),profile(roofline,x,2)+.052*(1-u*u))
                       for u in sample(-1,1,24)] for x in sample(roof_x0,roof_x1,40)], paint, reverse=True)


def screen(x0, x1, t, u):
    x = x0+(x1-x0)*t
    w = profile(roofline,x0,1)
    z = profile(roofline,x0,2)
    belt = shoulder(x1)[1]
    return (x + .057*math.sin(math.pi*t)*(1-u*u), u*(w+(.795-w)*t),
            (z+.052*(1-u*u))*(1-t)+(belt+.047*(1-u*u))*t+.045*math.sin(math.pi*t))


for front, x0, x1 in ((True,roof_x1,1.04),(False,roof_x0,-1.75)):
    grid('Windscreen' if front else 'Rear window', [[screen(x0,x1,t,u) for u in sample(-1,1,32)]
                                                    for t in sample(0,1,22)], glass, reverse=True)
    tube('Screen perimeter', [[screen(x0,x1,t,s) for t in sample(0,1,24)] for s in (-1,1)] +
         [[screen(x0,x1,t,u) for u in sample(-1,1,36)] for t in (0,1)], .017, black)

def wiper_point(t, u):
    x,y,z = screen(roof_x1,1.04,t,u)
    return x+.008,y,z+.01


tube('Windscreen wiper arms', [[wiper_point(.97,u),wiper_point(.89,u+.21)] for u in (-.68,.22)], .008, black)
tube('Windscreen wiper blades', [[wiper_point(.90-.025*t,u+t*.69) for t in sample(0,1,24)]
                                 for u in (-.80,.025)], .009, black)


def cabin_edge(x):
    if x < roof_x0:
        t = (x-roof_x0)/(-1.75-roof_x0)
        return screen(roof_x0,-1.75,t,1)[1:]
    if x > roof_x1:
        t = (x-roof_x1)/(1.04-roof_x1)
        return screen(roof_x1,1.04,t,1)[1:]
    return profile(roofline,x,1), profile(roofline,x,2)


def side_window(x, t, sign):
    y, z = cabin_edge(x)
    belt_width = .82 + .019*math.sin(math.pi*(x+1.75)/2.79)
    belt_z = shoulder(x)[1]
    return x, (belt_width*(1-t)+y*t+.013*math.sin(math.pi*t))*sign, belt_z*(1-t)+z*t


for sign in (-1,1):
    grid('Side glazing', [[side_window(x,t,sign) for t in sample(0,1,12)]
                           for x in sample(-1.75,1.04,62)], glass, reverse=sign == -1)
    tube('Side glass brightwork', [[side_window(x,t,sign) for x in sample(-1.75,1.04,62)]
                                 for t in (.018,.986)], .009, chrome)
    for x,w,mat in ((-1.3,.16,paint),(-.43,.083,black),(.91,.065,paint)):
        pillar = grid('Window pillar', [[side_window(u,t,sign) for t in sample(.02,.99,15)]
                                        for u in sample(x-w/2,x+w/2,5)], mat, reverse=sign == -1)
        pillar.location.y = sign*.004
    for x in (-1.03,-.12,.84):
        tube('Door shut line', [[side_point(x+.026*(1-t)**2,.306+t*(shoulder(x)[1]-.321),sign,.002)
                                for t in sample(0,1,22)]], .0028, dark)
    for x in (-.88,.04):
        rounded('Flush handle',(x,sign*(width_at(x,.90)+.003),shoulder(x)[1]-.084),(.177,.024,.030),.011,chrome)
    rounded('Mirror stalk',(.66,sign*.865,1.016),(.18,.15,.043),.02,black)
    rounded('Body-coloured mirror',(.64,sign*.971,1.054),(.249,.203,.125),.050,paint)
    rounded('Mirror glass',(.521,sign*.979,1.054),(.013,.160,.071),.024,chrome)

rounded('Dashboard',(.70,0,1.015),(.47,1.48,.13),.06,black)
rounded('Rear seat bench',(-.89,0,.975),(.42,1.34,.16),.065,leather)
for y in (-.42,.42):
    rounded('Front seat back',(-.20,y,1.058),(.19,.42,.40),.078,leather)
    # Detail stays visible through the preview glazing.
    rounded('Front head restraint',(-.225,y,1.294),(.13,.218,.153),.059,leather)
    rounded('Rear head restraint',(-1.10,y,1.181),(.14,.211,.130),.049,leather)
tube('Steering wheel', [[(.46,.395+.142*math.cos(t),1.097+.142*math.sin(t))
                         for t in sample(0,math.tau,36)]], .017, black)


def revolved(name, profile_points, mat, parent, sign):
    grid(name, [[(r*math.cos(t),sign*y,r*math.sin(t)) for t in sample(0,math.tau,64)]
                for r,y in profile_points], mat, parent, reverse=sign<0)


for x in axles:
    for sign in (-1,1):
        wheel = empty('Wheel pivot', (x,sign*.815,wheel_z), root)
        tyre_profile = [(.251,-.11),(.286,-.13),(.326,-.121),(.344,-.094),(.351,-.060),
                        (.351,.048),(.344,.088),(.327,.111),(.291,.124),(.252,.124),(.251,-.11)]
        revolved('Rounded tyre and sidewalls',tyre_profile,rubber,wheel,sign)
        revolved('Alloy rim',[(.248,-.08),(.248,.119),(.240,.133),(.226,.131),(.219,.105),(.219,-.08)],alloy,wheel,sign)
        revolved('Brake rotor',[(.039,.044),(.184,.044),(.184,.061),(.039,.061)],rotor,wheel,sign)
        revolved('Wheel centre',[(.001,.10),(.061,.10),(.061,.14),(.049,.15),(.001,.15)],alloy,wheel,sign)
        spoke_paths = []
        for i in range(10):
            t = math.tau*i/10
            for spread in (-1,1):
                spoke_paths.append([(r*math.cos(t+a*spread),sign*y,r*math.sin(t+a*spread))
                                    for r,y,a in [(.053,.133,.05),(.131,.124,.065),(.225,.119,.125)]])
        tube('Paired alloy spokes',spoke_paths,.010,alloy,wheel)
        for side in (-1,1):
            ring = [(.349*math.cos(t),sign*side*.060,.349*math.sin(t)) for t in sample(0,math.tau,64)]
            tube('Tread grooves', [ring], .0025,black,wheel)

# A studio rig lives in its own collection, so the car can be appended as one asset.
def move_to_studio(obj):
    for group in list(obj.users_collection):
        group.objects.unlink(obj)
    studio.objects.link(obj)


def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()


ground = material('Studio floor',(.31,.33,.35),.76)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.002))
bpy.context.object.name = 'Studio ground'
bpy.context.object.data.materials.append(ground)
move_to_studio(bpy.context.object)
world = bpy.data.worlds.new('Studio ambient')
world.use_nodes = True
background = next(node for node in world.node_tree.nodes if node.type == 'BACKGROUND')
background.inputs['Color'].default_value=(.51,.56,.63,1)
background.inputs['Strength'].default_value=.32
scene.world = world
for name, at, energy, size, depth in [
    ('Key softbox',(1.4,-3.6,5.8),1250,6,3),('Roof softbox',(-1,1.8,5.2),1100,7,2.4),
    ('Front fill',(5.6,2.6,2.8),570,4,3),('Side strip',(-3.2,-4.1,2.5),300,5,1.4),
]:
    data = bpy.data.lights.new(name,'AREA')
    data.energy = energy
    data.shape = 'RECTANGLE'
    data.size, data.size_y = size, depth
    obj = bpy.data.objects.new(name,data)
    studio.objects.link(obj)
    obj.location = at
    aim(obj,(0,0,.72))

for name, at in [('Front three quarter',(7.1,8.5,3.04)), ('Rear three quarter',(-7,-8.7,3.13))]:
    data = bpy.data.cameras.new(name)
    data.type = 'ORTHO'
    data.ortho_scale = 6.05
    camera = bpy.data.objects.new(name,data)
    studio.objects.link(camera)
    camera.location = at
    aim(camera,(0,0,.72))
scene.camera = bpy.data.objects['Front three quarter']
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 915
scene.render.resolution_percentage = 100
scene.render.filepath = str(Path.cwd()/'blender/traffic/executive-saloon-refined-preview.png')
for obj in bpy.context.selected_objects:
    obj.select_set(False)
root.select_set(True)
bpy.context.view_layer.objects.active = root
for screen_layout in bpy.data.screens:
    for area in screen_layout.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/traffic/executive-saloon-refined.blend'),compress=True)
bpy.ops.render.render(write_still=True)
