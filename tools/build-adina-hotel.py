"""Build an Adina Stuttgart hotel study from the user's photographs."""
import bpy,math
from pathlib import Path
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=.7
 return m
stone=mat('Light limestone cladding',(.79,.79,.75));stone2=mat('Alternating facade panels',(.71,.73,.71));glass=mat('Blue grey hotel windows',(.20,.29,.31));band=mat('Recessed glazed band',(.12,.22,.21));roof=mat('Roof equipment',(.28,.29,.28))
mats=[stone,stone2,glass,band,roof]
class Mesh:
 def __init__(self):self.v=[];self.f=[];self.mi=[]
 def box(self,x,y,z,w,d,h,m):
  n=len(self.v);self.v.extend([(x+a*w/2,y+b*d/2,z+c*h/2) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
  self.f.extend([tuple(n+i for i in f) for f in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]]);self.mi.extend([mats.index(m)]*6)
 def save(self,name):
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update()
  for m in mats:mesh.materials.append(m)
  for p,i in zip(mesh.polygons,self.mi):p.material_index=i
  c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c);o=bpy.data.objects.new(name,mesh);c.objects.link(o)
b=Mesh();b.box(0,0,9,66,23,18,stone);b.box(0,0,1.3,66.1,23.1,2.6,band)
b.box(-17,0,19.5,31,23,3,band);b.box(-17,0,43.0,31,23,44,stone);b.box(-17,0,65.3,12,8,.6,roof)
for floor in range(5):
 z=4.3+floor*2.9
 for i in range(22):
  x=-31.5+i*3
  for s in (-1,1):b.box(x,s*11.54,z,1.1,.10,1.95,glass)
 for i in range(7):
  y=-9+i*3
  for s in (-1,1):b.box(s*33.04,y,z,.1,1.1,1.95,glass)
for floor in range(13):
 z=23.0+floor*3.18
 for i in range(10):
  x=-31+i*3.1
  for s in (-1,1):
   b.box(x,s*11.55,z,1.35,.10,2.15,glass)
   b.box(x+.95,s*11.57,z,.22,.06,2.3,stone2)
 for i in range(7):
  y=-9+i*3
  for x in (-32.54,-1.46):b.box(x,y,z,.1,1.25,2.15,glass)
b.save('Adina hotel')
font=bpy.data.curves.new('Adina sign','FONT');font.body='Adina';font.align_x='CENTER';font.size=2;font.extrude=.02;font.materials.append(stone)
o=bpy.data.objects.new('Adina sign',font);bpy.data.collections['Adina hotel'].objects.link(o);o.location=(-22,-11.65,63);o.rotation_euler=(math.radians(90),0,0)
scene=bpy.context.scene;scene.world.use_nodes=True
bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.65,.73,.85,1);bg.inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(100,-140,90));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,30))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=105;scene.camera=cam
bpy.ops.object.light_add(type='SUN');bpy.context.object.rotation_euler=(.4,-.5,-.5);bpy.context.object.data.energy=2.2
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/adina-stuttgart.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/adina-stuttgart-preview.png');bpy.ops.render.render(write_still=True)
