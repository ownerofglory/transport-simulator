"""Build an editable, metric-scale traffic and pedestrian study kit in Blender."""
import bpy, math
from pathlib import Path
from mathutils import Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, color, metallic=0, rough=.65):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=m.diffuse_color; p.inputs['Metallic'].default_value=metallic; p.inputs['Roughness'].default_value=rough
    return m
paint=mat('CAR PAINT - recolour per instance',(.20,.39,.52),.45,.26)
glass=mat('Car glass - blue grey',(.075,.14,.18),.35,.2)
black=mat('Rubber and dark trim',(.028,.033,.036)); chrome=mat('Wheel alloy',(.47,.5,.5),.72,.26)
white=mat('Headlights',(.91,.91,.79),.1,.24); red=mat('Tail lights',(.54,.035,.025)); plate=mat('Number plates',(.85,.85,.78))
skins=[mat('Skin '+str(i),c) for i,c in enumerate([(.79,.57,.45),(.55,.32,.22),(.27,.14,.09),(.88,.7,.57),(.64,.42,.29),(.39,.22,.15)])]
hairs=[mat('Hair '+str(i),c) for i,c in enumerate([(.045,.03,.025),(.16,.095,.055),(.48,.32,.14),(.48,.45,.4),(.12,.06,.035),(.028,.025,.025)])]
tops=[mat('Clothing top '+str(i),c) for i,c in enumerate([(.14,.28,.40),(.64,.27,.25),(.23,.36,.25),(.60,.54,.42),(.28,.22,.37),(.77,.57,.20)])]
pants=[mat('Trousers '+str(i),c) for i,c in enumerate([(.12,.15,.19),(.17,.18,.22),(.24,.22,.19),(.24,.26,.27)])]

def collection(name):
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def move_collection(obj,c):
    for old in list(obj.users_collection): old.objects.unlink(obj)
    c.objects.link(obj)

def empty(name, loc, c, parent=None):
    o=bpy.data.objects.new(name,None); c.objects.link(o); o.location=loc
    if parent: o.parent=parent
    return o

def cube(name, loc, size, material, c, parent, bevel=.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('Soft edges','BEVEL'); mod.width=bevel; mod.segments=2
        mod2=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    o.data.materials.append(material); move_collection(o,c); o.parent=parent; return o

def sphere(name, loc, scale, material, c, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=loc); o=bpy.context.object; o.name=name
    o.scale=scale; o.data.materials.append(material); move_collection(o,c); o.parent=parent
    for p in o.data.polygons: p.use_smooth=True
    return o

def cylinder(name, loc, radius, depth, material, c, parent, along_y=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=depth, location=loc, rotation=(math.pi/2,0,0) if along_y else (0,0,0))
    o=bpy.context.object; o.name=name; o.data.materials.append(material); move_collection(o,c); o.parent=parent
    for p in o.data.polygons: p.use_smooth=True
    return o

def car(name, x, length, width, tall, rooflen):
    c=collection('CAR - '+name); root=empty('Car root - '+name,(x,0,0),c)
    root['units']='metres'; root['paint_material']='CAR PAINT - recolour per instance'; root['forward']='local +X'
    cube('Painted body',(0,0,.64),(length,width,.56),paint,c,root,.16)
    cube('Bumpers',(0,0,.43),(length+.06,width*.96,.14),black,c,root,.04)
    # Glazed upper cabin with painted roof and slim pillars.
    cube('Window cabin',(-.10,0,1.08+tall*.13),(rooflen,width*.82,.59+tall*.24),glass,c,root,.13)
    cube('Painted roof',(-.10,0,1.40+tall*.27),(rooflen*.9,width*.79,.09),paint,c,root,.06)
    for side in (-1,1):
        for px in (-rooflen*.27,rooflen*.24): cube('Window pillar',(px,side*width*.414,1.14+tall*.13),(.055,.035,.53+tall*.2),black,c,root,.008)
        cube('Door handle',(-.05,side*(width/2+.012),.83),(.25,.03,.035),chrome,c,root,.01)
        cube('Mirror',(.60,side*(width/2+.09),1.05),(.22,.18,.12),black,c,root,.04)
        for px in (-length*.31,length*.31):
            wheel=empty(('Rear' if px<0 else 'Front')+' wheel pivot '+str(side),(px,side*(width*.46),.32),c,root)
            cylinder('Tyre',(0,0,0),.32,.22,black,c,wheel,True)
            cylinder('Rim',(0,side*.12,0),.19,.025,chrome,c,wheel,True)
        for px,material in ((length/2+.012,white),(-length/2-.012,red)):
            cube('Lamp',(px,side*width*.34,.71),(.045,width*.22,.13),material,c,root,.02)
    for px in (-length/2-.03,length/2+.03): cube('Registration plate',(px,0,.55),(.035,.48,.12),plate,c,root,.01)
    return root

car('Compact hatchback',-6,3.8,1.72,0,1.85)
car('Estate wagon',0,4.55,1.8,.12,2.50)
car('City SUV',6,4.35,1.85,.62,2.25)

def person(name, x, stature, skin, hair, top, trousers, hair_style, coat):
    c=collection('PERSON - '+name); root=empty('Person root - '+name,(x,-5,0),c)
    root.scale=(stature,)*3; root['forward']='local -Y'; root['editable_parts']='hips, knees, shoulders, elbows and head'
    body=empty('Body pivot',(0,0,.88),c,root)
    cube('Torso',(0,0,.24),(.42,.24,.53 if coat else .46),top,c,body,.09)
    cube('Pelvis',(0,0,.0),(.32,.23,.18),trousers,c,body,.06)
    head=empty('Head pivot',(0,0,.53),c,body)
    cylinder('Neck',(0,0,.02),.06,.12,skin,c,head)
    sphere('Face',(0,-.005,.17),(.115,.102,.145),skin,c,head)
    sphere('Hair cap',(0,.014,.235),(.119,.106,.08),hair,c,head)
    if hair_style in ('long','bun'):
        sphere('Hair back',(0,.064,.12),(.115,.07,.17 if hair_style=='long' else .095),hair,c,head)
    if hair_style=='bun': sphere('Hair bun',(0,.11,.21),(.075,.06,.075),hair,c,head)
    if hair_style=='curly':
        for dx in (-.075,0,.075):
            for dy in (-.055,.035): sphere('Hair curl',(dx,dy,.25),(.052,.052,.055),hair,c,head)
    for side in (-1,1):
        arm=empty(('Left' if side<0 else 'Right')+' shoulder',(side*.23,0,.38),c,body)
        cube('Sleeve',(0,0,-.14),(.12,.14,.29),top,c,arm,.045)
        elbow=empty('Elbow',(0,0,-.29),c,arm)
        cube('Forearm',(0,0,-.12),(.10,.12,.25),top,c,elbow,.035)
        sphere('Hand',(0,0,-.275),(.053,.05,.07),skin,c,elbow)
        hip=empty(('Left' if side<0 else 'Right')+' hip',(side*.095,0,-.04),c,body)
        cube('Thigh',(0,0,-.20),(.15,.16,.41),trousers,c,hip,.05)
        knee=empty('Knee',(0,0,-.40),c,hip)
        cube('Shin',(0,0,-.17),(.12,.14,.35),trousers,c,knee,.04)
        cube('Shoe',(0,-.05,-.36),(.14,.27,.10),black,c,knee,.035)
    return root

for i, spec in enumerate([
 ('Adult short hair',.99,0,0,0,0,'short',False),('Adult long hair',1.03,1,1,1,1,'long',True),
 ('Adult curly hair',1.05,2,5,2,0,'curly',False),('Older adult',.95,3,3,3,2,'short',True),
 ('Adult bun',.91,4,4,4,1,'bun',False),('Young person',.75,5,1,5,3,'curly',False)]):
    name,scale,sk,ha,to,pa,style,coat=spec; person(name,-5.5+i*2.2,scale,skins[sk],hairs[ha],tops[to],pants[pa],style,coat)

scene=bpy.context.scene
scene.world.color=(.32,.32,.32)
bpy.ops.object.camera_add(location=(16,-25,16)); camera=bpy.context.object
camera.rotation_euler=(Vector((0,-2,0.7))-camera.location).to_track_quat('-Z','Y').to_euler(); camera.data.type='ORTHO'; camera.data.ortho_scale=20; scene.camera=camera
bpy.ops.object.light_add(type='AREA', location=(0,-8,15)); bpy.context.object.data.energy=2600; bpy.context.object.data.shape='DISK'; bpy.context.object.data.size=12
scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.render.resolution_x=1500; scene.render.resolution_y=850; scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/traffic/traffic-people-kit.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/traffic/traffic-people-kit-preview.png'); bpy.ops.render.render(write_still=True)
