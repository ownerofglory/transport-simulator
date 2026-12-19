"""Export the saved Schlossplatz hall in straight, track-relative coordinates."""
import gzip
import math
import tempfile
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/schlossplatz-stadtbahn.glb.gz'
CURVE = .00245
# The modern decks span y=-22..58 in the authored model. The simulator's stop
# and the Live position are centered on that high deck.
HIGH_DECK_CENTER = 18
# glTF changes Blender's longitudinal +Y to -Z.
RAIL_START_Y, RAIL_END_Y = -83, 45
scene = bpy.context.scene
assert scene.name.startswith('01 Schlossplatz'), 'Open the platform hall scene before exporting.'
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}

def track_coordinates(p):
    # Invert the perpendicular offsets used to form every station section.
    y = p.y
    for _ in range(5):
        d = 2 * CURVE * y
        dx = p.x - CURVE * y * y
        y -= (y - d * dx - p.y) / (1 - 2 * CURVE * dx + d * d)
    return ((p.x - CURVE*y*y) * math.hypot(1, 2*CURVE*y), y - HIGH_DECK_CENTER, p.z)

for collection in scene.collection.children:
    if collection.name[:2] not in {'01','02','03','04','05','06','07','08'}:
        continue
    for obj in collection.objects:
        if obj.type not in {'MESH','CURVE','FONT'} or obj.name.startswith(('Tunnel termination', 'Tunnel approach slab')):
            continue
        section = 'HistoricPlatforms' if collection.name.startswith('05') else 'Station'
        rail_object = obj.name.startswith(('Gleis 1 · Schienen', 'Gleis 2 · Schienen'))
        if collection.name.startswith('01') and (obj.name.startswith(('Gleis 1','Gleis 2','Angular basalt'))):
            section = 'RunningWay'
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if not mesh or not mesh.polygons:
            evaluated.to_mesh_clear()
            continue
        positions = [track_coordinates(obj.matrix_world @ v.co) for v in mesh.vertices]
        is_ballast = obj.name.startswith('Angular basalt')
        for face in mesh.polygons:
            if is_ballast and face.index // 5 % 5:
                continue
            material = mesh.materials[face.material_index]
            points = [positions[i] for i in face.vertices]
            if section == 'RunningWay':
                if all(point[1] < RAIL_START_Y for point in points) or all(point[1] > RAIL_END_Y for point in points):
                    continue
                points = [(x,max(RAIL_START_Y,min(RAIL_END_Y,y)),z) for x,y,z in points]
            groups = [(section, points)]
            if rail_object and obj.name.split(' · ')[-1].startswith(('Schienenfuß','Schienensteg','Schienenkopf')):
                center = -2.10 if obj.name.startswith('Gleis 1') else 2.10
                if all(abs(point[0]-center-.2825) < .085 for point in points):
                    # Explore uses a wider legacy gauge. Preserve the shared
                    # running rail there with a separately positioned meter rail.
                    groups.append(('ExploreMeterRails', [(x-.3325,y,z) for x,y,z in points]))
            for group, polygon in groups:
                verts, faces, smooth, linked = batches.setdefault((group,material), ([],[],[],{}))
                indices = []
                for point in polygon:
                    key = (tuple(round(value,6) for value in point), face.use_smooth)
                    index = linked.get(key)
                    if index is None:
                        index = len(verts)
                        linked[key] = index
                        verts.append(point)
                    indices.append(index)
                if len(set(indices)) >= 3:
                    faces.append(indices)
                    smooth.append(face.use_smooth)
        evaluated.to_mesh_clear()

# Seal the ceiling between the photo-matched portal lintels and the higher
# generic tunnel bore. The opening below remains clear for both trains.
portal_mat = next(mat for mat in bpy.data.materials if mat.name.startswith('Sooted slab'))
verts, faces, smooth, _ = batches.setdefault(('Station',portal_mat), ([],[],[],{}))
def seal(x1, x2, y1, y2, low, high):
    start = len(verts)
    verts.extend((x,y,z) for x,y,z in [
        (x1,y1,low),(x2,y1,low),(x2,y2,low),(x1,y2,low),
        (x1,y1,high),(x2,y1,high),(x2,y2,high),(x1,y2,high)
    ])
    faces.extend(tuple(start+i for i in face) for face in
        ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
    smooth.extend([False]*6)

for y in (41,-81):
    seal(-9.4,9.4,y-.6,y+.6,4.76,7.2)
# Behind the folded baffle, close the gap between the vault and the track slab.
for x1,x2 in ((-3.85,-3.65),(3.65,3.85)):
    for y in range(-81,41,2):
        seal(x1,x2,y,y+2,4.30,4.84)

export = bpy.data.scenes.new('Schlossplatz Runtime')
bpy.context.window.scene = export
parents = {}
for (section, mat), (verts, faces, smooth, _) in batches.items():
    if section not in parents:
        parent = bpy.data.objects.new(section,None)
        export.collection.objects.link(parent)
        parents[section] = parent
    mesh = bpy.data.meshes.new(section + ' ' + mat.name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.validate(verbose=False)
    obj = bpy.data.objects.new(mesh.name,mesh)
    export.collection.objects.link(obj)
    obj.parent = parents[section]
    nodes = mat.node_tree.nodes
    surface = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    for socket in (surface.inputs['Base Color'],surface.inputs['Normal']):
        for link in list(socket.links):
            mat.node_tree.links.remove(link)
    if mat.name.startswith(('Ivory granite','Grey-brown ballast','Ivory square mosaic','Sooted slab')):
        attr = mesh.color_attributes.new(name='Surface variation',type='BYTE_COLOR',domain='POINT')
        colors = []
        for x,y,z in verts:
            tone = .952 + .018*math.sin(11*x+9*y+13*z) + .019*math.cos(19*x-21*y)
            colors.extend((tone,tone,tone,1))
        attr.data.foreach_set('color',colors)
        mesh.color_attributes.active_color = attr

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
        export_lights=False, export_texcoords=False, export_vertex_color='ACTIVE')
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
print(OUT, OUT.stat().st_size)
