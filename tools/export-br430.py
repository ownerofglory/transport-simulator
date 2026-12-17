"""Export the Stuttgart BR 430 asset from the open db-br430-stuttgart.blend.

Run with Blender in background mode and pass the raw GLB path after "--".
Pass that GLB and the destination gzip path to tools/pack-dt812.mjs.
The asset uses metres and maps Blender X to Three.js Z, Y to X, and Z to Y.
"""
import bpy
import bmesh
import collections
import json
import math
import struct
import sys
from array import array
from pathlib import Path

scene = bpy.context.scene
train = next(c for c in scene.collection.children if c.name == "BR 430 · exterior")
deps = bpy.context.evaluated_depsgraph_get()
output = Path(sys.argv[-1]) if "--" in sys.argv else Path("/tmp/br430.glb")
data = {
    "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}],
    "nodes": [], "meshes": [], "accessors": [], "bufferViews": [],
    "buffers": [], "materials": [],
}
payload = bytearray()
palette = {}


def accessor(values, kind, component, extrema=False):
    offset = len(payload)
    payload.extend(values.tobytes())
    view = len(data["bufferViews"])
    data["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(payload) - offset})
    stride = 3 if kind == "VEC3" else 1
    entry = {"bufferView": view, "componentType": component, "count": len(values) // stride, "type": kind}
    if extrema:
        components = [values[axis::stride] for axis in range(stride)]
        entry["min"] = [min(component) for component in components]
        entry["max"] = [max(component) for component in components]
    data["accessors"].append(entry)
    return len(data["accessors"]) - 1


def material(mat):
    if mat.name in palette:
        return palette[mat.name]
    shader = next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
    base_color = list(shader.inputs["Base Color"].default_value if shader else mat.diffuse_color)
    item = {
        "name": mat.name,
        "doubleSided": True,
        "pbrMetallicRoughness": {
            "baseColorFactor": base_color,
            "metallicFactor": shader.inputs["Metallic"].default_value if shader else 0,
            "roughnessFactor": shader.inputs["Roughness"].default_value if shader else .15,
        },
    }
    if mat.name.startswith("Glazing •"):
        item["alphaMode"] = "BLEND"
        base_color[3] = .20 if "saloon" in mat.name else .14
    if shader:
        level = shader.inputs["Emission Strength"].default_value
        emission = shader.inputs["Emission Color"].default_value
        if level > 0:
            item["emissiveFactor"] = [min(1.0, c * level) for c in emission[:3]]
    palette[mat.name] = len(data["materials"])
    data["materials"].append(item)
    return palette[mat.name]


def orientation(position, center=0):
    return [position.y, position.z, position.x - center]


def seat_anchors(objects, center):
    pans = [o.matrix_world.translation.copy() for o in objects if o.name.startswith("Seat · molded pan")]
    seats = []
    for obj in objects:
        if not obj.name.startswith("Seat · patterned cushion"):
            continue
        p = obj.matrix_world.translation
        pan = min(pans, key=lambda a: (a.x-p.x)**2 + (a.y-p.y)**2)
        yaw = 0 if p.x > pan.x else math.pi
        seats.append({"x":p.y, "y":p.z + .05, "z":p.x-center, "yaw":yaw, "floorY":1.037})
    return seats


def category(obj):
    name = obj.name
    if name.startswith("LCD ceiling mounting shroud"):
        return ("fixed",)
    if name.startswith(("LCD ", "Passenger display ", "Destination LED dot matrix",
                        "Primary coil spring", "Plinth inspection cover perforations",
                        "Convector dark perforations", "Perforated ceiling air return")):
        return None
    if obj.parent and obj.parent.name.startswith("Door leaf origin"):
        return ("door", obj.parent.name)
    return ("fixed",)


def collect(objects, center):
    groups = collections.defaultdict(dict)
    for obj in objects:
        if obj.type not in ("MESH", "CURVE", "FONT"):
            continue
        key = category(obj)
        if key is None:
            continue
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        if not mesh or not mesh.materials:
            evaluated.to_mesh_clear()
            continue
        # The Blender model samples curved boundaries densely. Collapse the
        # flat areas before triangulating while preserving separate trim.
        if len(mesh.vertices) > 160 and obj.type == "MESH":
            topology = bmesh.new()
            topology.from_mesh(mesh)
            bmesh.ops.dissolve_limit(topology, angle_limit=.015,
                                    verts=list(topology.verts), edges=list(topology.edges),
                                    delimit={"MATERIAL"})
            topology.to_mesh(mesh)
            topology.free()
            mesh.update()
        mesh.calc_loop_triangles()
        normals = mesh.corner_normals
        transform = evaluated.matrix_world
        normal_matrix = transform.to_3x3().inverted_safe().transposed()
        vertices = {}
        for triangle in mesh.loop_triangles:
            mat = material(mesh.materials[triangle.material_index])
            positions, output_normals, indices = groups[key].setdefault(
                mat, (array("f"), array("f"), array("I")))
            for i, loop in zip(triangle.vertices, triangle.loops):
                n = (normal_matrix @ normals[loop].vector).normalized()
                ident = (i, mat, *(round(c, 4) for c in n))
                index = vertices.get(ident)
                if index is None:
                    p = transform @ mesh.vertices[i].co
                    index = len(positions) // 3
                    vertices[ident] = index
                    positions.extend(orientation(p, center))
                    output_normals.extend(orientation(n))
                indices.append(index)
        evaluated.to_mesh_clear()
    return groups


def attach(parent, node):
    parent["children"].append(len(data["nodes"]))
    data["nodes"].append(node)


def append_root(name, objects, center, car=False, cab_end=0):
    objects = sorted(objects, key=lambda o: o.name)
    index = len(data["nodes"])
    node = {"name": name, "children": [], "extras": {"centerOffsetM": center}}
    data["nodes"].append(node)
    data["scenes"][0]["nodes"].append(index)
    if car:
        node["extras"]["seatAnchors"] = seat_anchors(objects, center)
        for obj in objects:
            if obj.name.startswith("Passenger information LCD housing"):
                p = obj.matrix_world.translation
                for facing in (-1, 1):
                    attach(node, {
                        "name": "screen",
                        "translation": [p.y, p.z + .001, p.x - center + facing * .066],
                        "extras": {"facing": facing},
                    })
        if cab_end:
            attach(node, {
                "name": "cabSign",
                "translation": [0, 3.354, cab_end * 33.01 - center],
                "extras": {"facing": cab_end, "tilt": -.47},
            })
    groups = collect(objects, center)
    for key, parts in groups.items():
        primitives = []
        for mat, (pos, norm, indices) in parts.items():
            primitives.append({
                "material": mat, "indices": accessor(indices, "SCALAR", 5125),
                "attributes": {"POSITION": accessor(pos, "VEC3", 5126, True),
                               "NORMAL": accessor(norm, "VEC3", 5126)},
            })
        extras = {}
        if key[0] == "door":
            pivot = bpy.data.objects[key[1]]
            extras = {"slideDirection": -1 if pivot.name.endswith(" a") else 1,
                      "side": 1 if pivot.matrix_world.translation.y > 0 else -1}
        attach(node, {"name": key[0], "mesh": len(data["meshes"]), "extras": extras})
        data["meshes"].append({"primitives": primitives})


for idx in range(4):
    car = next(c for c in train.children if c.name.startswith(f"{idx+1:02d} ·"))
    pivot = next(o for o in car.objects if o.name.startswith("Car body origin"))
    append_root(f"car{idx}", car.all_objects, pivot.matrix_world.translation.x,
                car=True, cab_end=-1 if idx == 0 else 1 if idx == 3 else 0)
for idx in range(3):
    joint = next(c for c in train.children if c.name.startswith(f"Gangway {idx+1} "))
    bridge = next(o for o in joint.objects if o.name.startswith("Gangway • floating bridge tread"))
    append_root(f"gangway{idx}", joint.all_objects, bridge.matrix_world.translation.x)
for idx in range(5):
    bogie = next(c for c in train.children if c.name.startswith(f"Bogie {idx+1} "))
    pivot = next(o for o in bogie.objects if o.name.startswith("Bogie origin"))
    append_root(f"bogie{idx}", bogie.all_objects, pivot.matrix_world.translation.x)

data["buffers"].append({"byteLength": len(payload)})
encoded = json.dumps(data, separators=(",", ":")).encode()
encoded += b" " * (-len(encoded) % 4)
output.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(encoded) + len(payload)) +
                   struct.pack("<I4s", len(encoded), b"JSON") + encoded +
                   struct.pack("<I4s", len(payload), b"BIN\0") + payload)
print(output, len(payload), "bytes")
