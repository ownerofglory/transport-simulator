"""Create the Budapester Platz hotel using OSM relation 21173554's outer outline.

Footprint © OpenStreetMap contributors (ODbL); facade and height are photo estimates.
Coordinates use the simulator's west/north orientation, centred on the OSM bounds.
"""
import bpy, math
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=m.diffuse_color
 return m
stone=mat('Pale structural grid',(.79,.79,.76)); glass=mat('Dark recessed glazing',(.15,.21,.23)); base=mat('Ground floor stone',(.68,.69,.66)); trim=mat('Dark mullions',(.16,.18,.19)); sign=mat('Hotel sign panel',(.84,.84,.82)); roof=mat('Flat roof',(.43,.44,.43))
mats=[stone,glass,base,trim,sign,roof]
coords=[(48.7905528,9.1850222),(48.7907786,9.1852358),(48.7909261,9.1853669),(48.7908737,9.1854468),(48.7906921,9.1857308),(48.7905445,9.1859638)]
lat0=(max(p[0] for p in coords)+min(p[0] for p in coords))/2;lon0=(max(p[1] for p in coords)+min(p[1] for p in coords))/2
points=[Vector((-(lon-lon0)*73360,-(lat-lat0)*111320,0)) for lat,lon in coords]
collection=bpy.data.collections.new('Budapester mapped hotel');bpy.context.scene.collection.children.link(collection)
class Mesh:
 def __init__(self,name):self.name=name;self.v=[];self.f=[];self.mi=[]
 def box(self,center,axis,length,depth,height,material):
  x,y,z=center;ax,ay=axis;nx,ny=-ay,ax;n=len(self.v)
  for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:self.v.append((x+a*length/2*ax+b*depth/2*nx,y+a*length/2*ay+b*depth/2*ny,z+c*height/2))
  self.f.extend([tuple(n+i for i in f) for f in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]]);self.mi.extend([mats.index(material)]*6)
 def save(self):
  mesh=bpy.data.meshes.new(self.name);mesh.from_pydata(self.v,[],self.f);mesh.update()
  for m in mats:mesh.materials.append(m)
  for p,i in zip(mesh.polygons,self.mi):p.material_index=i
  obj=bpy.data.objects.new(self.name,mesh);collection.objects.link(obj)
  return obj
height=25.1; ground=5.0; floorheight=(height-ground)/6
shell=Mesh('Hotel shell and roof')
for i in range(len(points)):
 a,b=points[i],points[(i+1)%len(points)]; delta=b-a;axis=delta.normalized();mid=(a+b)*.5
 shell.box((mid.x,mid.y,(height+ground)/2),(axis.x,axis.y),delta.length,.12,height-ground,glass)
 shell.box((mid.x,mid.y,ground/2),(axis.x,axis.y),delta.length,.12,ground,glass)
# The street falls by about two metres along the building.
footing=Mesh('Stone footing')
for i in range(len(points)):
 a,b=points[i],points[(i+1)%len(points)];axis=(b-a).normalized();mid=(a+b)*.5
 footing.box((mid.x,mid.y,-2),(axis.x,axis.y),(b-a).length,.4,4,base)
footing.save()
# Triangulated roof on the mapped outline.
vs=[Vector((p.x,p.y,height)) for p in points]
for tri in tessellate_polygon([vs]):
 n=len(shell.v);shell.v.extend(tuple(vs[v] if isinstance(v,int) else v) for v in tri);shell.f.append((n,n+1,n+2));shell.mi.append(mats.index(roof))
shell.save()
grid=Mesh('Facade grid, windows and ground columns')
for i in range(len(points)):
 a,b=points[i],points[(i+1)%len(points)];delta=b-a;axis=delta.normalized();length=delta.length;count=max(1,round(length/2.1));mid=(a+b)*.5
 for floor in range(7):
  z=ground+floor*floorheight
  grid.box((mid.x,mid.y,z),(axis.x,axis.y),length,.32,.27,stone)
 for j in range(count+1):
  pt=a+delta*j/count
  grid.box((pt.x,pt.y,(ground+height)/2),(axis.x,axis.y),.24,.32,height-ground,stone)
  if j%2==0:grid.box((pt.x,pt.y,ground/2),(axis.x,axis.y),.55,.65,ground,base)
 for j in range(count):
  pt=a+delta*(j+.55)/count
  grid.box((pt.x,pt.y,(ground+height)/2),(axis.x,axis.y),.06,.2,height-ground,trim)
grid.save()
# A distinct projecting sign on the long station-facing side, kept editable.
a,b=points[4],points[5];v=(b-a).normalized();mid=a+(b-a)*.48;normal=Vector((-v.y,v.x,0));placard=Mesh('Vertical hotel sign');placard.box((mid.x+normal.x*.35,mid.y+normal.y*.35,15),(v.x,v.y),2.3,.5,9,sign);placard.save()
lettering=mat('Hotel lettering',(.44,.035,.07))
font=bpy.data.curves.new('Hotel name','FONT');font.body='Hampton';font.align_x='CENTER';font.size=1.1;font.extrude=.01;font.materials.append(lettering)
text=bpy.data.objects.new('Hotel name',font);collection.objects.link(text)
text.location=(mid.x+normal.x*.62,mid.y+normal.y*.62,15)
text.rotation_mode='QUATERNION'
text.rotation_quaternion=Matrix(((0,-v.x,normal.x),(0,-v.y,normal.y),(-1,0,0))).to_quaternion()
collection['source']='OSM relation 21173554, © OpenStreetMap contributors (ODbL)'
collection['anchor_lat']=lat0;collection['anchor_lon']=lon0
scene=bpy.context.scene;scene.world.use_nodes=True
bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.65,.73,.85,1);bg.inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=(75,-90,57));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,11))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=105;scene.camera=cam
bpy.ops.object.light_add(type='SUN');bpy.context.object.rotation_euler=(.4,-.5,-.5);bpy.context.object.data.energy=2.2
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'blender/buildings/budapester-platz-hotel-mapped.blend'),compress=True)
scene.render.filepath=str(Path.cwd()/'blender/buildings/budapester-platz-hotel-mapped-preview.png');bpy.ops.render.render(write_still=True)
