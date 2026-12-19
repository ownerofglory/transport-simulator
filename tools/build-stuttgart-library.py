"""Model Stadtbibliothek with a separately controllable illuminated glass facade."""
import bpy, math
from pathlib import Path
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=m.diffuse_color
 return m
stone=mat('White concrete',(.84,.84,.82));glass=mat('Glass block',(.55,.65,.68));dark=mat('Dark window recess',(.10,.14,.15))
mats=[stone,glass,dark]
class Builder:
 def __init__(self):self.v=[];self.f=[];self.mi=[]
 def box(self,x,y,z,w,d,h,m):
  n=len(self.v);self.v.extend([(x+a*w/2,y+b*d/2,z+c*h/2) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
  self.f.extend([tuple(n+i for i in f) for f in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]]);self.mi.extend([mats.index(m)]*6)
 def save(self,name):
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update()
  for m in mats:mesh.materials.append(m)
  for p,i in zip(mesh.polygons,self.mi):p.material_index=i
  c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c);o=bpy.data.objects.new(name,mesh);c.objects.link(o)
structure=Builder();panes=Builder();width=44;height=40;step=4.75
structure.box(0,0,height/2,width,width,height,stone)
for side in (-1,1):
 for floor in range(8):
  z=3.0+floor*step
  for col in range(9):
   t=-19+col*step
   for orientation in (0,1):
    def box(builder,along,depth,z,w,d,h,m):
     if orientation==0:builder.box(along,side*depth,z,w,d,h,m)
     else:builder.box(side*depth,along,z,d,w,h,m)
    box(panes,t,22.03,z,4.0,.07,4.0,glass)
    box(structure,t,22.12,z,1.15,.12,2.4,dark)
    for k in (-1.5,-1,-.5,.5,1,1.5):
     box(structure,t+k,22.10,z,.045,.1,4,stone)
     box(structure,t,22.10,z+k,4,.1,.045,stone)
structure.save('Stadtbibliothek structure');panes.save('Stadtbibliothek glass')
scene=bpy.context.scene;scene.world.use_nodes=True
bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.65,.73,.85,1);bg.inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(80,-110,65));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,20))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=82;scene.camera=cam
bpy.ops.object.light_add(type='SUN');bpy.context.object.rotation_euler=(.4,-.5,-.5);bpy.context.object.data.energy=2.2
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/stadtbibliothek.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/stadtbibliothek-preview.png');bpy.ops.render.render(write_still=True)
