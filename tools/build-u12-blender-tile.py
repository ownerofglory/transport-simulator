"""Build a *provisional* U12 Blender tile from processed OSM/DGM data.

blender -b --factory-startup --python-exit-code 1 --python tools/build-u12-blender-tile.py -- TILE.json MODELS.json OUTPUT.blend
MODELS.json is exported from Stuttgart.blend by export-stuttgart-models.py.
Buildings are footprint-based massing, not verified reconstructions. The
output is a Blender review asset and is not a simulator scenery package.
"""
import json
import math
import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index('--') + 1:]
tile_path, models_path, output_path = map(Path, args)
tile = json.loads(tile_path.read_text())
models = json.loads(models_path.read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'U12 tile %s %s' % tuple(tile['tile'])
e0, n0 = (1000 * p for p in tile['tile'])
scene['crs'] = tile['crs']
scene['tile_origin_easting_m'] = e0
scene['tile_origin_northing_m'] = n0
scene['height_datum'] = tile['heightDatum']
scene['status'] = 'provisional OSM footprint massing; verify facades and placement'


def collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

terrain_col = collection('Terrain - LGL DGM1')
building_col = collection('Buildings - OSM footprint massing')
asset_col = collection('Street assets - mapped OSM features')
markers_col = collection('Mapped features needing model selection')

def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    p = next(node for node in m.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    return m

facade = material('Neutral massing - facade unverified', (.64, .62, .57))
roof = material('Neutral roof - unverified', (.35, .29, .26))
ground_mat = material('Ground', (.24, .33, .21))
window_mat = material('Window glazing', (.11, .16, .19))
trim_mat = material('Window reveals', (.78, .77, .70))

step = tile['terrainStepM']
side = 2000 // step + 1
assert len(tile['terrain']) == side * side
vertices = [(x * step, y * step, tile['terrain'][y * side + x]) for y in range(side) for x in range(side)]
faces = [(y * side + x, y * side + x + 1, (y + 1) * side + x + 1, (y + 1) * side + x)
         for y in range(side - 1) for x in range(side - 1)]
mesh = bpy.data.meshes.new('DGM preview mesh')
mesh.from_pydata(vertices, [], faces); mesh.update(); mesh.materials.append(ground_mat)
obj = bpy.data.objects.new('DGM ground 10m preview', mesh); terrain_col.objects.link(obj)
obj['source'] = 'LGL DGM1; 10 m sampling; individual object elevations from 1 m raster'


def mesh_model(key):
    data = models[key]
    coords = data['mm']
    verts = [(coords[i] / 1000, -coords[i+2] / 1000, coords[i+1] / 1000) for i in range(0, len(coords), 3)]
    triangles = data['triangles']
    faces = [triangles[i:i+3] for i in range(0, len(triangles), 4)]
    mesh = bpy.data.meshes.new('Stuttgart asset ' + key)
    mesh.from_pydata(verts, [], faces); mesh.update()
    colors = {}
    for i, face in enumerate(mesh.polygons):
        rgb = triangles[4*i+3]
        if rgb not in colors:
            colors[rgb] = len(colors)
            mesh.materials.append(material(f'{key} {rgb:06x}', tuple(((rgb >> shift) & 255) / 255 for shift in (16,8,0))))
        face.material_index = colors[rgb]
    return mesh

# Signal nodes are often on the carriageway; leave markers until a curb and
# direction can be derived from mapped roads.
kind_model = {'tree': 'streetTree', 'street_lamp': 'lamp',
              'bench': 'bench', 'waste_basket': 'bin', 'bus_stop': 'busStop', 'traffic_signal': 'signal'}
meshes = {key: mesh_model(key) for key in set(kind_model.values()) if key in models}

for f in tile['features']:
    x, y, z = f['utm']; x -= e0; y -= n0
    kind = f['kind']
    if kind == 'building':
        ring = f['outline'][:-1]
        if len(ring) < 3: continue
        tags = f.get('tags', {})
        try: levels = max(1, min(20, float(tags.get('building:levels', 3))))
        except ValueError: levels = 3
        try: height = max(2, min(80, float(tags.get('height', levels * 3))))
        except ValueError: height = levels * 3
        base = [(a - e0, b - n0, z) for a, b in ring]
        top = [(a, b, z + height) for a, b, _ in base]
        count = len(base)
        polys = [(i, (i+1)%count, (i+1)%count+count, i+count) for i in range(count)]
        polys.append(tuple(range(count, 2 * count)))
        # Add shallow window frames and glazing to the footprint walls.
        # These are generic facade details; the windows are not surveyed.
        vertices = base + top
        material_indices = [0] * len(polys)
        material_indices[-1] = 1
        area = sum(ring[i][0] * ring[(i+1) % count][1] - ring[(i+1) % count][0] * ring[i][1] for i in range(count))
        sign = 1 if area > 0 else -1
        def panel(ax, ay, bx, by, z0, z1, material_index):
            i = len(vertices)
            vertices.extend([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)])
            polys.append((i, i+1, i+2, i+3)); material_indices.append(material_index)
        floors = max(1, min(20, round(levels)))
        storey = height / floors
        for i in range(count):
            a, b = base[i], base[(i+1) % count]
            dx, dy = b[0]-a[0], b[1]-a[1]
            width = math.hypot(dx, dy)
            bays = int(width / 3.2)
            if bays < 1: continue
            dx, dy = dx / width, dy / width
            ox, oy = sign * dy, -sign * dx
            for floor in range(floors):
                sill = z + floor * storey + storey * .24
                h = min(1.65, storey * .52)
                for col in range(bays):
                    center = width * (col + .5) / bays
                    w = min(1.3, width / bays * .52)
                    x1 = a[0] + dx * (center - w/2 - .09) + ox * .04
                    y1 = a[1] + dy * (center - w/2 - .09) + oy * .04
                    x2, y2 = x1 + dx * (w + .18), y1 + dy * (w + .18)
                    panel(x1, y1, x2, y2, sill-.09, sill+h+.09, 3)
                    x1 = a[0] + dx * (center - w/2) + ox * .06
                    y1 = a[1] + dy * (center - w/2) + oy * .06
                    panel(x1, y1, x1+dx*w, y1+dy*w, sill, sill+h, 2)
        mesh = bpy.data.meshes.new(f['id'] + ' footprint')
        mesh.from_pydata(vertices, [], polys); mesh.update()
        for mat in (facade, roof, window_mat, trim_mat): mesh.materials.append(mat)
        for poly, index in zip(mesh.polygons, material_indices): poly.material_index = index
        obj = bpy.data.objects.new(f['id'] + ' - provisional facade', mesh); building_col.objects.link(obj)
        obj['facade_details'] = 'generic; windows and roof not surveyed'
        obj['height_is_estimate'] = 'height' not in tags
    elif kind in kind_model and kind_model[kind] in meshes and (kind != 'traffic_signal' or 'poleUtm' in f):
        if kind == 'traffic_signal':
            x, y, z = f['poleUtm']; x -= e0; y -= n0
        obj = bpy.data.objects.new(f['id'] + ' - ' + kind, meshes[kind_model[kind]])
        asset_col.objects.link(obj); obj.location = (x, y, z)
        if kind == 'traffic_signal': obj.rotation_euler.z = f['roadDirectionRadians']
        obj['orientation_unverified'] = True
    else:
        obj = bpy.data.objects.new(f['id'] + ' - ' + kind + ' marker', None)
        markers_col.objects.link(obj); obj.location = (x, y, z); obj.empty_display_size = 1
    obj['osm_id'] = f['id']
    obj['source_tags'] = json.dumps(f.get('tags', {}), ensure_ascii=False)

output_path.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(output_path.resolve()))
print('saved tile', output_path, 'features', len(tile['features']))
