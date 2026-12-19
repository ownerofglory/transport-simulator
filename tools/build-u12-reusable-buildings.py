"""Build representative U12 building studies using the documented station styles.

Run from the repository root with Blender in background mode. Dimensions are
based on the six cached U12 southern corridor extracts described in the guide.
"""
import bpy
import math
from pathlib import Path
from mathutils import Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = mat.diffuse_color
    return mat

mats = [material('Warm plaster',(.76,.70,.62)), material('Pale plaster',(.78,.78,.73)),
        material('Red brown tiles',(.39,.16,.11)), material('Dark roof',(.20,.20,.20)),
        material('Glazing',(.12,.22,.27)), material('White frames',(.89,.88,.84)),
        material('Concrete',(.50,.50,.47)), material('Red balcony screen',(.53,.12,.10))]

class Model:
    def __init__(self, name, x, note):
        self.name,self.x,self.note=name,x,note
        self.v,self.f,self.m=[],[],[]
    def box(self,x,y,z,w,d,h,mat):
        n=len(self.v)
        self.v.extend([(x+dx*w/2,y+dy*d/2,z+dz*h/2) for dx,dy,dz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
        self.f.extend([tuple(n+i for i in f) for f in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]])
        self.m.extend([mat]*6)
    def gable(self,w,d,eave,rise,mat,cx=0,cy=0):
        n=len(self.v); self.v.extend([(cx-w/2,cy-d/2,eave),(cx+w/2,cy-d/2,eave),(cx+w/2,cy+d/2,eave),(cx-w/2,cy+d/2,eave),(cx-w/2,cy,eave+rise),(cx+w/2,cy,eave+rise)])
        for face,mid in [((0,1,5,4),mat),((3,4,5,2),mat),((0,4,3),0),((1,2,5),0)]:self.f.append(tuple(n+i for i in face));self.m.append(mid)
    def window(self,x,y,z,w=1.25,h=1.55):
        self.box(x,y,z,w+.14,.12,h+.14,5);self.box(x,y-.07,z,w,.06,h,4);self.box(x,y-.11,z,.05,.05,h,5)
    def finish(self):
        mesh=bpy.data.meshes.new(self.name);mesh.from_pydata(self.v,[],self.f);mesh.update()
        for mat in mats:mesh.materials.append(mat)
        for face,index in zip(mesh.polygons,self.m):face.material_index=index
        obj=bpy.data.objects.new(self.name,mesh);collection=bpy.data.collections.new(self.name);bpy.context.scene.collection.children.link(collection);collection.objects.link(obj)
        obj.location.x=self.x;obj['station_style']=self.note;obj['dimensions']='metres, illustrative';return obj

def side_windows(b,w,d,floors):
    for side in (-1,1):
        for floor in range(floors):
            for y in (-d*.28,d*.28):
                b.box(side*(w/2+.055),y,1.55+floor*2.9,.12,1.2,1.55,5)
                b.box(side*(w/2+.13),y,1.55+floor*2.9,.05,1.05,1.42,4)

b=Model('U12 compact gabled house',-55,'Sonnenberg, Riedsee, Vaihinger Straße')
b.box(0,0,3.2,12,9,6.4,0);b.gable(12.5,9.5,6.4,2.7,2)
for floor in range(2):
    for x in (-4,-1.4,1.4,4):b.window(x,-4.55,1.55+floor*2.9)
b.box(0,-4.64,1.15,1.1,.12,2.3,4)
for x in (-3,3):
    b.box(x,-2.9,7.15,1.35,1.2,1.45,0);b.gable(1.5,1.35,7.9,.55,2,x,-2.9);b.window(x,-3.56,7.3,.8,.85)
side_windows(b,12,9,2);b.finish()

b=Model('U12 elongated residential row',-18,'Möhringen, Hallschlag')
b.box(0,0,4.7,24,11,9.4,1);b.gable(24.4,11.4,9.4,2.5,2)
for floor in range(3):
    for i in range(8):b.window(-10.4+i*3,-5.56,1.55+floor*2.9)
for x in (-7.5,1.5,7.5):b.box(x,-5.65,1.2,1.2,.12,2.4,4)
side_windows(b,24,11,3);b.finish()

b=Model('U12 modern office block',20,'Degerloch Albstraße, Lapp Kabel')
b.box(0,0,6.8,24,11,13.6,1);b.box(0,0,13.75,24.3,11.3,.3,6)
for floor in range(4):
    for i in range(8):b.window(-10.4+i*3,-5.58,1.7+floor*3.1,2.35,2.1)
    b.box(0,-5.69,3.1+floor*3.1,24,.12,.17,6)
side_windows(b,24,11,4);b.finish()

b=Model('U12 stepped apartment block',61,'Möhringen Bahnhof, Hallschlag')
b.box(-4,0,6.6,20,12,13.2,1);b.box(12,3,6.6,12,18,13.2,1);b.box(-4,0,13.35,20.2,12.2,.3,6);b.box(12,3,13.35,12,18.2,.3,6)
for floor in range(4):
    for x in (-12,-8,-4,0,4,8):
        b.window(x,-6.06,1.6+floor*3.05,1.7,1.7)
        if floor>0 and x in (-8,0,8):
            b.box(x,-6.7,1+floor*3.05,3,1.3,.18,6);b.box(x,-7.3,1.5+floor*3.05,3,.12,.9,7 if x==0 else 5)
for floor in range(4):
    for y in (-3,0,3):
        b.box(-14.06,y,1.55+floor*2.9,.12,1.2,1.55,5);b.box(-14.13,y,1.55+floor*2.9,.05,1.05,1.42,4)
b.finish()
scene=bpy.context.scene;scene.world.use_nodes=True
background=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');background.inputs['Color'].default_value=(.64,.72,.82,1);background.inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(100,-170,95));camera=bpy.context.object;camera.rotation_euler=(Vector((5,0,5))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=160;scene.camera=camera
bpy.ops.object.light_add(type='SUN');bpy.context.object.rotation_euler=(math.radians(30),math.radians(-25),math.radians(-25));bpy.context.object.data.energy=2.2
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1500;scene.render.resolution_y=650;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/u12-reusable-buildings.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/u12-reusable-buildings-preview.png');bpy.ops.render.render(write_still=True)
