"""Build illustrative, reusable Dobelstraße historic buildings in Blender.

Run from the repository root with Blender in background mode. Dimensions are metres;
front facades face -Y and each mesh origin is centred at ground level.
"""
import bpy
import math
from pathlib import Path
from mathutils import Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, color, roughness=.8):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = roughness
    return m

sand = mat('Warm sandstone', (.64,.53,.42))
brick = mat('Muted red brick', (.56,.34,.27))
cream = mat('Pale limestone', (.75,.69,.60))
base = mat('Rusticated dark sandstone', (.38,.32,.28))
trim = mat('Carved stone surrounds', (.72,.64,.53))
white = mat('Painted window frames', (.81,.79,.72))
glass = mat('Blue grey window glass', (.14,.21,.23), .28)
roof = mat('Weathered red roof tiles', (.32,.20,.17))
metal = mat('Dark balcony ironwork', (.13,.13,.12))
door = mat('Dark timber doors', (.22,.15,.11))
mats = [sand,brick,cream,base,trim,white,glass,roof,metal,door]

class Building:
    def __init__(self, name, display_x):
        self.name, self.display_x = name, display_x
        self.v, self.f, self.mi = [], [], []
    def shape(self, verts, faces, material):
        n = len(self.v); self.v.extend(verts)
        self.f.extend([tuple(n+i for i in f) for f in faces]); self.mi.extend([mats.index(material)]*len(faces))
    def box(self,x,y,z,w,d,h,material):
        self.shape([(x+a*w/2,y+b*d/2,z+c*h/2) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]],[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],material)
    def hiproof(self,w,d,z,rise):
        e=.32; ridge=max(0,(w-d)*.5)
        self.shape([(-w/2-e,-d/2-e,z),(w/2+e,-d/2-e,z),(w/2+e,d/2+e,z),(-w/2-e,d/2+e,z),(-ridge,0,z+rise),(ridge,0,z+rise)],[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],roof)
    def window(self,x,y,z,w=1.05,h=1.75,ornate=False):
        self.box(x,y-.04,z,w+.28,.16,h+.24,trim)
        self.box(x,y-.14,z,w,.06,h,glass)
        self.box(x,y-.19,z,.055,.05,h,white)
        self.box(x,y-.19,z+.16,w,.05,.05,white)
        self.box(x,y-.16,z-h/2-.14,w+.38,.25,.12,trim)
        if ornate:
            self.box(x,y-.16,z+h/2+.18,w+.38,.25,.13,trim)
            self.shape([(x-w*.68,y-.30,z+h/2+.24),(x+w*.68,y-.30,z+h/2+.24),(x,y-.30,z+h/2+.60),(x-w*.68,y-.08,z+h/2+.24),(x+w*.68,y-.08,z+h/2+.24),(x,y-.08,z+h/2+.60)],[(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],trim)
    def finish(self,w,d,h):
        mesh=bpy.data.meshes.new(self.name); mesh.from_pydata(self.v,[],self.f); mesh.update()
        for m in mats: mesh.materials.append(m)
        for poly,i in zip(mesh.polygons,self.mi): poly.material_index=i
        obj=bpy.data.objects.new(self.name,mesh)
        c=bpy.data.collections.new(self.name); bpy.context.scene.collection.children.link(c); c.objects.link(obj)
        obj.location.x=self.display_x
        obj['footprint_width_m']=w;obj['footprint_depth_m']=d;obj['eaves_height_m']=h
        obj['front']='-Y';obj['origin']='centre of footprint at ground level'
        return obj

def make(name, x, w, d, floors, wall, bays, bay=False, balcony=False):
    b=Building(name,x); h=floors*3.25; front=-d/2
    b.box(0,0,h/2,w,d,h,wall)
    b.box(0,0,1.35,w+.08,d+.08,2.7,base)
    for z in [2.7]+[3.25*i for i in range(1,floors)]+[h-.18,h+.08]:
        b.box(0,0,z,w+.30,d+.30,.14,trim)
    for side in [-1,1]:
        b.box(side*(w/2-.25),front-.09,h/2,.32,.18,h,trim)
    xs=[-w/2+1.5+i*(w-3)/(bays-1) for i in range(bays)]
    for floor in range(floors):
        z=1.52+floor*3.25
        for i,xx in enumerate(xs):
            if floor==0 and i==bays//2: continue
            b.window(xx,front-.05,z,.95 if floor==0 else 1.05,1.55 if floor==0 else 1.78,ornate=(floor in (1,2)))
    b.box(0,front-.15,1.15,1.55,.18,2.3,door)
    b.box(0,front-.27,2.4,1.9,.26,.18,trim)
    if bay:
        bx=-w*.22; bw=2.55
        b.box(bx,front-.45,8.0,bw,1,9.3,wall)
        for fl in range(1,min(floors,4)):
            z=1.52+fl*3.25
            b.window(bx,front-1.0,z,1.35,1.8,False)
            b.box(bx,front-.52,z-1.0,bw+.18,1.08,.16,trim)
    if balcony:
        for fl in [1,2]:
            z=fl*3.25+.12
            b.box(w*.20,front-.70,z,3.3,1.5,.18,trim)
            b.box(w*.20,front-1.38,z+.55,3.3,.07,.07,metal)
            for i in range(11):b.box(w*.20-1.5+i*.3,front-1.38,z+.5,.045,.06,.95,metal)
    b.hiproof(w,d,h+.1,2.8)
    for xx in [-w*.28,w*.28]:
        b.box(xx,0,h+2.2,.65,.65,2.1,base)
    for xx in [-w*.26,w*.26]:
        b.box(xx,front*.62,h+.8,1.35,.8,1.2,roof)
        b.window(xx,front*.62-.42,h+.9,.68,.75)
    return b.finish(w,d,h)

make('Dobel 01 - narrow sandstone bay',-38,13,12,4,sand,4,True)
make('Dobel 02 - red brick ornate frontage',-19,18,13,4,brick,6,False,True)
make('Dobel 03 - limestone twin bays',4,19,14,4,cream,6,True,True)
make('Dobel 04 - broad sandstone block',30,24,14,4,sand,8,False,True)

def office(name, x, w, d, floors, bands):
    b=Building(name,x); height=floors*3.1; front=-d/2
    b.box(0,0,height/2,w,d,height,cream)
    b.box(0,0,height+.15,w+.8,d+.8,.3,trim)
    b.box(0,front-.05,1.35,w-.8,.15,2.4,glass)
    for floor in range(1,floors):
        z=1.55+floor*3.1
        if bands:
            b.box(0,front-.08,z,w-1.6,.15,1.45,base)
            for col in range(int((w-2)/1.7)):
                xx=-(w-2)/2+.85+col*1.7
                b.box(xx,front-.17,z,1.48,.06,1.2,glass)
                b.box(xx,front-.21,z,.04,.04,1.2,white)
        else:
            for col in range(int((w-2)/2.5)):
                xx=-(w-2)/2+1.25+col*2.5
                b.box(xx,front-.08,z,1.75,.15,1.35,glass)
                b.box(xx,front-.18,z,.06,.05,1.35,white)
                b.box(xx,front-.12,z-.8,1.9,.18,.1,trim)
    return b.finish(w,d,height)

office('Olgaeck 01 - ribbon window office',60,28,15,6,True)
office('Olgaeck 02 - concrete grid block',92,25,14,5,False)
scene=bpy.context.scene
scene.world.use_nodes=True
bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs['Color'].default_value=(.66,.74,.85,1);bg.inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(65,-170,65));cam=bpy.context.object
cam.rotation_euler=(Vector((25,0,8))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=155;scene.camera=cam
bpy.ops.object.light_add(type='SUN',location=(0,-50,60));bpy.context.object.rotation_euler=(math.radians(25),math.radians(-25),math.radians(-25));bpy.context.object.data.energy=2.0
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=1600;scene.render.resolution_y=650;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/dobelstrasse-building-kit.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/dobelstrasse-building-kit-preview.png');bpy.ops.render.render(write_still=True)
