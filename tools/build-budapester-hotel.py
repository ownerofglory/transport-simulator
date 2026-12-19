"""Build a reference-inspired Budapester Platz hotel study in Blender.

Dimensions are visual estimates in metres. The two photographs do not establish
an exact surveyed footprint or the concealed elevations.
"""
import bpy
import math
from pathlib import Path
from mathutils import Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color, roughness=.8, metallic=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = roughness
    p.inputs['Metallic'].default_value = metallic
    return m

stone = material('Light warm facade panels', (.79,.79,.76))
shadow = material('Recessed facade shadow', (.105,.13,.145))
glass = material('Dark blue grey glazing', (.19,.26,.29), .3, .15)
metal = material('Dark window mullions', (.20,.22,.23), .42, .3)
base = material('Ground floor stone', (.70,.70,.67))
roof = material('Roof and parapet', (.48,.49,.48))
sign = material('Sign backing', (.86,.86,.83))
red = material('Sign lettering burgundy', (.46,.04,.08))
mats = [stone, shadow, glass, metal, base, roof, sign, red]
# Estimated acute plan angle at the trackside corner; refine from a surveyed footprint.
plan_shear = -.36

class Part:
    def __init__(self, name): self.name,self.v,self.f,self.mi=name,[],[],[]
    def box(self,x,y,z,w,d,h,mat):
        n=len(self.v)
        self.v.extend([(x+a*w/2,y+b*d/2,z+c*h/2) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
        self.f.extend([tuple(n+i for i in f) for f in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]])
        self.mi.extend([mats.index(mat)]*6)
    def finish(self,collection):
        self.v = [(x + plan_shear*y, y, z) for x,y,z in self.v]
        mesh=bpy.data.meshes.new(self.name); mesh.from_pydata(self.v,[],self.f);mesh.update()
        for mat in mats:mesh.materials.append(mat)
        for polygon,index in zip(mesh.polygons,self.mi): polygon.material_index=index
        obj=bpy.data.objects.new(self.name,mesh);collection.objects.link(obj)
        return obj

collection=bpy.data.collections.new('Budapester Platz hotel');bpy.context.scene.collection.children.link(collection)
width,depth,ground,storey,floors = 58,32,5.0,3.35,6
height=ground+storey*floors
structure=Part('Building mass and recessed ground floor')
structure.box(0,0,(ground+height)/2,width,depth,height-ground,shadow)
structure.box(0,3.0,ground/2,width-1.6,depth-6,ground,glass)
structure.box(-4,-depth/2+3.7,ground/2,width-9,4.6,ground,glass)
structure.box(0,0,height+.15,width+.3,depth+.3,.3,roof)
for x in [-width/2+1+i*4 for i in range(15)]:
    structure.box(x,-depth/2+.5,ground/2,.7,.9,ground,base)
for y in [-depth/2+1+i*4 for i in range(8)]:
    structure.box(width/2-.5,y,ground/2,.9,.7,ground,base)
# Deep portal at the trackside corner is framed without filling the opening.
structure.box(width/2-4,-depth/2+3,ground/2,.6,6,ground,base)
structure.finish(collection)

facade=Part('White facade grid and dark vertical glazing')
for floor in range(floors):
    z=ground+floor*storey+storey/2
    for side in (-1,1):
        y=side*(depth/2+.03)
        facade.box(0,y,z,width-.4,.12,storey-.3,glass)
        for col in range(29):
            x=-width/2+1+col*2
            facade.box(x,y+side*.10,z,.26,.25,storey,stone)
            facade.box(x+.7,y+side*.15,z,.07,.07,storey-.35,metal)
        facade.box(0,y+side*.11,ground+floor*storey,width+.15,.3,.28,stone)
    for side in (-1,1):
        x=side*(width/2+.03)
        facade.box(x,0,z,.12,depth-.4,storey-.3,glass)
        for col in range(16):
            y=-depth/2+1+col*2
            facade.box(x+side*.10,y,z,.25,.26,storey,stone)
            facade.box(x+side*.15,y+.7,z,.07,.07,storey-.35,metal)
        facade.box(x+side*.11,0,ground+floor*storey,.3,depth+.15,.28,stone)
facade.finish(collection)

branding=Part('Projecting vertical hotel sign')
branding.box(7,-depth/2-.34,16,2.4,.48,9.5,sign)
branding.finish(collection)
# Plain text remains editable and is kept separate from the building meshes.
font=bpy.data.curves.new('Hotel sign text','FONT');font.body='Hampton';font.align_x='CENTER';font.size=1.15;font.extrude=.01
text=bpy.data.objects.new('Editable hotel sign lettering',font);collection.objects.link(text)
text.location=(7+plan_shear*(-depth/2-.60),-depth/2-.60,16)
text.rotation_mode='QUATERNION'
text.rotation_quaternion=__import__('mathutils').Euler((math.radians(90),0,0)).to_quaternion() @ __import__('mathutils').Euler((0,0,math.radians(-90))).to_quaternion()
font.materials.append(red)
collection['dimensions_note']='Approximate visual study; footprint and elevations not surveyed.'
collection['origin_note']='Centred at ground level, trackside facade faces -Y.'

scene=bpy.context.scene
scene.world.use_nodes=True
background=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
background.inputs['Color'].default_value=(.62,.73,.85,1);background.inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(78,-100,55));camera=bpy.context.object
camera.rotation_euler=(Vector((0,0,11))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=90;scene.camera=camera
bpy.ops.object.light_add(type='SUN');bpy.context.object.rotation_euler=(math.radians(24),math.radians(-28),math.radians(-32));bpy.context.object.data.energy=2.1
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/budapester-platz-hotel.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/budapester-platz-hotel-preview.png');bpy.ops.render.render(write_still=True)
