"""Export the authored Staatsgalerie and Weinsteige cuttings as route-relative GLBs."""
import gzip
import math
import operator
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
source = bpy.context.scene
is_staatsgalerie = source.name == 'Staatsgalerie · Stadtbahn'
assert is_staatsgalerie or source.name == 'Weinsteige · Stadtbahn'


def authored_center(y):
    if is_staatsgalerie:
        return .00014 * y * y
    if y < -195:
        d = y + 195
        return -21.30 + .253 * d + .00148 * d * d
    if y < -74:
        d = y + 74
        return -1.09668 - .02736 * d - .0025 * d * d - .00000738 * d ** 3
    return .00057 * y * y + .057 * y if y < 77 else 7.76953 + .14478 * (y - 77)


def coordinates(point, origin):
    x, y, z = point
    grade = -.0246 if is_staatsgalerie else .031
    lateral = x - authored_center(y)
    # Toward Degerloch, glTF +X is the left (uphill) side of the alignment.
    return (-lateral if is_staatsgalerie else lateral), origin - y, z - grade * y


def track_centers(y):
    centers = [-5.62, -1.34, 7.66]
    if y < -52:
        offsets = [-11.3, -1.65, 7.3]
        t = min(1, (-y - 52) / 56)
    else:
        offsets = [-.65, 1.5, -1.4]
        t = min(1, max(0, (y - 54) / 54))
    return [x + offset * t * t for x, offset in zip(centers, offsets)]


def clip(face, plane, keep):
    result = []
    for a, b in zip(face, face[1:] + face[:1]):
        if keep(a.y, plane):
            result.append(a)
        if keep(a.y, plane) != keep(b.y, plane):
            result.append(a.lerp(b, (plane - a.y) / (b.y - a.y)))
    return result


def sections(face):
    lo = min(point.y for point in face)
    hi = max(point.y for point in face)
    if hi - lo <= 4:
        yield face
        return
    for start in range(math.floor(lo / 3) * 3, math.ceil(hi / 3) * 3, 3):
        part = clip(clip(face, start, operator.ge), start + 3, operator.le)
        if len(part) >= 3:
            yield part


RAILS = ('Rail web', 'Flanged rail web', 'Polished rail head', 'Grey aggregate bed',
         'Track sleepers', 'Baseplates', 'Visible ballast stones', 'Wooden sleepers',
         'Rail fastenings', 'Grey granite aggregate')
SCENERY = ('Woodland foliage', 'Forest tree trunks', 'Forest boughs', 'Park tree crowns',
           'Park trees')
EXCLUDE = ('Dark terminal section', 'Distant tunnel end shadows', 'Lift shell opening · cutter',
           'Sports fence ·', 'Frit dots on platform shelter glass')


def export_station(filename, start, end, origin):
    bpy.context.window.scene = source
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    batches = {}
    for obj in source.objects:
        if obj.type not in {'MESH', 'CURVE', 'FONT'} or obj.name.startswith(EXCLUDE) or ' · chain link' in obj.name:
            continue
        if any(c.name.startswith('10') for c in obj.users_collection):
            continue
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        mirror_text = not is_staatsgalerie and obj.type == 'FONT' and len(mesh.vertices) > 0
        if mirror_text:
            # Counter-mirror each label about its own centre before reflecting the scene.
            center_x = (min(v.co.x for v in mesh.vertices) + max(v.co.x for v in mesh.vertices)) / 2
            bounds = []
            for vertex in mesh.vertices:
                point = vertex.co.copy()
                point.x = 2 * center_x - point.x
                bounds.append(obj.matrix_world @ point)
        else:
            bounds = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
        is_rails = obj.name.startswith(RAILS) or ' · ballast bed' in obj.name
        is_landscape = obj.name.startswith(SCENERY)
        for face in mesh.polygons:
            if obj.name.startswith(('Grey granite aggregate', 'Visible ballast stones')) and face.index // 6 % 7:
                continue
            if obj.name.startswith('Woodland foliage') and face.index // 40 % 3:
                continue
            if obj.name.startswith(('Baseplates', 'Rail fastenings')) and face.index // 12 % 2:
                continue
            points = [bounds[index] for index in face.vertices]
            if not is_staatsgalerie and not mirror_text:
                points.reverse()
            if is_landscape and (max(p.y for p in points) > end + 4 or min(p.y for p in points) < start - 4
                                or abs(sum(p.x - authored_center(p.y) for p in points) / len(points)) > 43):
                continue
            if min(p.y for p in points) > end or max(p.y for p in points) < start:
                continue
            points = clip(clip(points, start, operator.ge), end, operator.le)
            if len(points) < 3:
                continue
            section = 'Station'
            if is_rails:
                section = 'RunningWay'
                if is_staatsgalerie:
                    y = sum(p.y for p in points) / len(points)
                    x = sum(p.x for p in points) / len(points) - authored_center(y)
                    index = min(enumerate(track_centers(y), 1), key=lambda track: abs(track[1] - x))[0]
                    section = f'Track{index}'
            material = mesh.materials[face.material_index]
            vertices, faces, smooth, known = batches.setdefault((section, material), ([], [], [], {}))
            for part in sections(points):
                polygon = []
                for p in part:
                    coords = coordinates(p, origin)
                    key = (*(round(c, 5) for c in coords), face.use_smooth)
                    if key not in known:
                        known[key] = len(vertices)
                        vertices.append(coords)
                    polygon.append(known[key])
                polygon = list(dict.fromkeys(polygon))
                if len(polygon) > 2:
                    faces.append(polygon)
                    smooth.append(face.use_smooth)
        ev.to_mesh_clear()

    scene = bpy.data.scenes.new(filename)
    bpy.context.window.scene = scene
    parents = {}
    for (section, material), (vertices, faces, smooth, _) in batches.items():
        if section not in parents:
            parents[section] = bpy.data.objects.new(section, None)
            scene.collection.objects.link(parents[section])
        m = material.copy()
        nodes, links = m.node_tree.nodes, m.node_tree.links
        bsdf = next(node for node in nodes if node.type == 'BSDF_PRINCIPLED')
        output = next(node for node in nodes if node.type == 'OUTPUT_MATERIAL')
        links.new(bsdf.outputs[0], output.inputs['Surface'])
        for socket in [bsdf.inputs['Base Color'], bsdf.inputs['Normal']]:
            for link in list(socket.links):
                links.remove(link)

        mesh = bpy.data.meshes.new(section + ' · ' + material.name)
        mesh.from_pydata(vertices, [], faces)
        mesh.materials.append(m)
        mesh.polygons.foreach_set('use_smooth', smooth)
        mesh.validate(verbose=False)
        mesh.update()
        if material.name.startswith(('Pale', 'Light warm', 'Weathered', 'Grey cast', 'Canopy green', 'Schlossgarten')):
            colors = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
            rgb = []
            for x, y, z in vertices:
                tone = .90 + .055 * math.sin(13 * x + 17 * y + 11 * z) + .040 * math.cos(23 * x - 19 * y)
                rgb.extend((tone, tone, tone, 1))
            colors.data.foreach_set('color', rgb)
            mesh.color_attributes.active_color = colors
        obj = bpy.data.objects.new(mesh.name, mesh)
        scene.collection.objects.link(obj)
        obj.parent = parents[section]
    assert set(parents) == ({'Station', 'Track1', 'Track2', 'Track3'} if is_staatsgalerie else {'Station', 'RunningWay'})
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'station.glb'
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
                                  export_lights=False, export_texcoords=False, export_vertex_color='ACTIVE')
        out = ROOT / f'public/data/stations/{filename}.glb.gz'
        out.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
        print(out, out.stat().st_size)
    bpy.context.window.scene = source
    bpy.data.batch_remove(ids={scene, *scene.objects})


for obj in source.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 2
        obj.data.extrude = 0

if is_staatsgalerie:
    export_station('staatsgalerie-stadtbahn', -91, 91, 0)
else:
    export_station('weinsteige-stadtbahn', -124, 101, 0)
    export_station('weinsteige-fenster', -443, -258, -350)
