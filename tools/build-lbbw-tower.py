"""Build an LBBW tower study from user-supplied photographs; dimensions are estimates."""
import bpy, math
from pathlib import Path
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,c,rough=.7,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 return m
glass=mat('Blue grey reflective glazing',(.16,.29,.34),.28,.2); white=mat('White clad service cores',(.78,.80,.79));metal=mat('Curtain wall mullions',(.41,.46,.47),.4,.4); dark=mat('Recessed glazed core',(.08,.14,.16))
collection=bpy.data.collections.new('LBBW tower');bpy.context.scene.collection.children.link(collection)
def cube(name,loc,scale,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 for c in list(o.users_collection):c.objects.unlink(o)
 collection.objects.link(o);o.data.materials.append(material);return o
def cylinder(name,loc,radius,height,material,verts=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=radius,depth=height,location=loc);o=bpy.context.object;o.name=name
 for c in list(o.users_collection):c.objects.unlink(o)
 collection.objects.link(o);o.data.materials.append(material);return o
cylinder('Rounded glass tower',(-11,0,26),12,52,glass)
for i in range(48):
 angle=2*math.pi*i/48;x=-11+12.05*math.cos(angle);y=12.05*math.sin(angle)
 cylinder('Vertical mullion', (x,y,26),.07,52,metal,8)
for floor in range(16):
 z=1.5+floor*3.2
 bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=6,location=(-11,0,z),major_radius=12.05,minor_radius=.09)
 o=bpy.context.object;o.name='Circular floor band'
 for c in list(o.users_collection):c.objects.unlink(o)
 collection.objects.link(o);o.data.materials.append(metal)
cube('Core slot',(4,0,30),(3,9,60),dark)
for x in (1,7):cube('Tall white core',(x,0,30.5),(3,10,61),white)
cube('Stair tower glazing',(13,0,27),(7,8,54),glass)
for z in [3.2*i for i in range(17)]:
 cube('Stair floor',(13,-4.1,z),(7,.22,.18),metal)
for i in range(16):
 a=Vector((10,-4.3,i*3.2+.35));b=Vector((16,-4.3,(i+1)*3.2-.35))
 if i%2:a.x,b.x=16,10
 d=b-a;o=cube('Diagonal stair flight',(a+b)/2,(.18,.18,d.length),white);o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
for x in (17,20,23,26,29):
 for y in (-4,4):cube('Atrium upright',(x,y,24),(.15,.15,48),metal)
for z in [3+6*i for i in range(8)]:
 for y in (-4,4):cube('Atrium beam',(23,y,z),(12,.2,.2),metal)
font=bpy.data.curves.new('LBBW letters','FONT');font.body='LBBW';font.align_x='CENTER';font.size=3.0;font.extrude=.03;font.materials.append(white)
o=bpy.data.objects.new('LBBW sign',font);collection.objects.link(o);o.location=(-11,-12.16,46.8);o.rotation_euler=(math.radians(90),0,0)
scene=bpy.context.scene;scene.world.use_nodes=True;bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.65,.73,.85,1);bg.inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(75,-120,70));cam=bpy.context.object;cam.rotation_euler=(Vector((2,0,28))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=90;scene.camera=cam
bpy.ops.object.light_add(type='SUN');bpy.context.object.rotation_euler=(.4,-.5,-.5);bpy.context.object.data.energy=2.2
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=1100;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/lbbw-tower.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/lbbw-tower-preview.png');bpy.ops.render.render(write_still=True)
