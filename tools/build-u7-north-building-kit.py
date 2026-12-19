"""Create reusable, reference-inspired northern Stuttgart building studies in Blender.

Run: blender -b --factory-startup --python tools/build-u7-north-building-kit.py
"""
import bpy
import math
from pathlib import Path
from mathutils import Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for collection in list(bpy.data.collections):
    if collection.users == 0:
        bpy.data.collections.remove(collection)


def material(name, color, roughness=0.8):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Roughness'].default_value = roughness
    return mat

plaster = material('Warm pale plaster', (0.72, 0.71, 0.67))
cream = material('Sandstone panels', (0.72, 0.67, 0.59))
concrete = material('Concrete shadow', (0.34, 0.36, 0.37))
window = material('Recessed blue grey glazing', (0.105, 0.16, 0.19), .35)
frame = material('Window frames', (0.79, 0.80, 0.78))
blue = material('Pastel blue balconies', (0.35, 0.53, 0.67))
mint = material('Pastel green balconies', (0.48, 0.67, 0.57))
yellow = material('Pastel yellow balconies', (0.73, 0.69, 0.37))
roof = material('Roof', (0.24, 0.26, 0.27))
materials = [plaster, cream, concrete, window, frame, blue, mint, yellow, roof]

class Building:
    def __init__(self, name, x):
        self.name, self.x = name, x
        self.vertices, self.faces, self.indices = [], [], []
    def box(self, x, y, z, sx, sy, sz, mat):
        n = len(self.vertices)
        self.vertices.extend([(self.x+x+dx*sx/2, y+dy*sy/2, z+dz*sz/2)
                              for dx,dy,dz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
        self.faces.extend([tuple(n+i for i in f) for f in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]])
        self.indices.extend([materials.index(mat)]*6)
    def glazing(self, x, y, z, width=1.15, height=1.55):
        self.box(x,y,z,width+.13,.10,height+.13,frame)
        self.box(x,y-.07,z,width,.05,height,window)
        self.box(x,y-.11,z,.045,.045,height,frame)
    def save(self):
        mesh=bpy.data.meshes.new(self.name); mesh.from_pydata(self.vertices, [], self.faces); mesh.update()
        for mat in materials: mesh.materials.append(mat)
        for poly,index in zip(mesh.polygons,self.indices): poly.material_index=index
        obj=bpy.data.objects.new(self.name,mesh)
        collection=bpy.data.collections.new(self.name); bpy.context.scene.collection.children.link(collection);collection.objects.link(obj)
        obj.location.x=self.x
        for v in mesh.vertices:v.co.x-=self.x
        return obj

# Six-storey modern building with contrasting recessed vertical entrance bays.
b=Building('U7 north - modern panel block', -95)
b.box(0,0,9.3,54,13,18.6,cream);b.box(0,0,18.85,54.3,13.3,.5,roof)
for floor in range(6):
    z=1.7+floor*3.05
    for col in range(19):
        x=-25+col*2.75
        if 5 <= col <= 7 or 12 <= col <= 14:
            b.glazing(x,-6.53,z,1.42,2.25)
            b.box(x+.76,-6.67,z,.12,.19,2.65,yellow)
        elif col%2==0:b.glazing(x,-6.53,z,.72,1.95)
for x in [-8.5,10.5]:b.box(x,-6.67,1.25,2.5,.18,2.5,window)
b.save()

# Repeatable tower frontage with alternating balcony colours.
b=Building('U7 north - Freiberg slab', 0)
b.box(0,0,22.4,64,15,44.8,plaster);b.box(0,0,45,64.4,15.4,.4,roof)
for i in range(6):
    x=-27+i*10.8; tint=[blue,mint,yellow][i%3]
    b.box(x,0,23,2.1,15.4,46,tint)
    for floor in range(14):
        z=1.8+floor*3.05
        for dx in [-2.7,2.7]:b.glazing(x+dx,-7.53,z,1.2,1.55)
        b.box(x+5.25,-8.25,z-.75,5.6,1.55,.18,concrete)
        b.box(x+5.25,-9.0,z-.2,5.6,.16,.95,tint)
        b.box(x+5.25,-7.63,z,4.7,.12,1.65,window)
        b.box(x+5.25,-7.74,z,.07,.07,1.65,frame)
for side in [-1,1]:
    for floor in range(14):
        for y in [-4,0,4]:b.box(side*32.06,y,1.8+floor*3.05,.12,1.15,1.55,window)
b.save()

# Narrow Neugereut-style tower with recessed stacked balconies.
b=Building('U7 north - Neugereut tower', 95)
b.box(0,0,21,19,15,42,plaster);b.box(0,0,42.2,19.5,15.5,.4,roof)
for floor in range(13):
    z=1.9+floor*3.05
    for x in [-6.4,0,6.4]:
        b.glazing(x,-7.53,z,1.25,1.55)
        if x:
            b.box(x,-8.1,z-.8,4.2,1.25,.18,concrete)
            b.box(x,-8.7,z-.22,4.2,.14,.95,plaster)
            b.box(x,-7.64,z,3.8,.12,1.65,window)
for side in [-1,1]:
    for floor in range(13):
        for y in [-4,0,4]:b.box(side*9.56,y,1.9+floor*3.05,.12,1.15,1.55,window)
b.box(0,-7.62,1.4,2.5,.15,2.8,window);b.save()

scene=bpy.context.scene
scene.world.use_nodes=True
background=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
background.inputs['Color'].default_value=(0.62,0.70,0.8,1)
background.inputs['Strength'].default_value=0.8
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.camera_add(location=(170,-250,130))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,20))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=245;scene.camera=cam
bpy.ops.object.light_add(type='SUN',location=(0,-50,90));bpy.context.object.rotation_euler=(math.radians(25),math.radians(-25),math.radians(-25));bpy.context.object.data.energy=2.2
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1500;scene.render.resolution_y=650;scene.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/u7-north-building-kit.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/u7-north-building-kit-preview.png');bpy.ops.render.render(write_still=True)
