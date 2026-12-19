"""Run in Blender with blender/vehicles/ssb-dt812-tango-interior.blend open.

Exports one reversible DT8.12 unit. Coordinates are metres, with Y up
and Z along the track. Only the two cars and their gangway are included.
"""
import bpy
import bmesh
import collections
import json
import struct
import sys
from array import array
from pathlib import Path
from mathutils import Vector

scene = bpy.context.scene
train = next(c for c in scene.collection.children if c.name.startswith("DT8.12 · Four car bodies"))
unit = next(c for c in train.children if c.name.startswith("Unit 1"))
deps = bpy.context.evaluated_depsgraph_get()
output = Path(sys.argv[-1]) if "--" in sys.argv else Path("/tmp/dt812.glb")
data = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}],
        "nodes": [], "meshes": [], "accessors": [], "bufferViews": [],
        "buffers": [], "materials": []}
payload = bytearray()
palette = {}

def accessor(values, kind, component, extrema=False):
    while len(payload) % 4:
        payload.append(0)
    offset = len(payload)
    payload.extend(values.tobytes())
    view = len(data["bufferViews"])
    data["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(payload)-offset})
    stride = 3 if kind == "VEC3" else 1
    entry = {"bufferView": view, "componentType": component, "count": len(values)//stride, "type": kind}
    if extrema:
        entry.update(min=[min(values[i::stride]) for i in range(stride)], max=[max(values[i::stride]) for i in range(stride)])
    data["accessors"].append(entry)
    return len(data["accessors"])-1

def material(mat):
    if mat.name in palette:
        return palette[mat.name]
    shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    color = list(shader.inputs["Base Color"].default_value if shader else mat.diffuse_color)
    item = {"name": mat.name, "doubleSided": True, "pbrMetallicRoughness": {
        "baseColorFactor": color, "metallicFactor": shader.inputs["Metallic"].default_value,
        "roughnessFactor": shader.inputs["Roughness"].default_value}}
    if mat.name.startswith(("Passenger windows", "Cab windscreen ·")):
        item["alphaMode"] = "BLEND"
        item["pbrMetallicRoughness"]["baseColorFactor"] = [.37,.53,.60,.28]
    if mat.name.startswith(("Warm-white light", "LCD ·", "Green console")):
        item["emissiveFactor"] = [c*.65 for c in color[:3]]
    palette[mat.name] = len(data["materials"])
    data["materials"].append(item)
    return palette[mat.name]

def category(obj, direction):
    name = obj.name
    if name.startswith(("U8 Vaihingen", "Screen route", "Screen destination", "Upcoming stop",
                        "Blue header", "Route label box")):
        return None
    if name.startswith("Backlit LCD screen") and obj.data.materials[0].name.startswith("LCD · blue"):
        p = obj.matrix_world.translation
        # The two faces of a housing are 182 mm apart.
        nose = -39.11+.384 if direction>0 else -.384
        distance = (p.x-nose)*direction
        face = direction*(1 if distance > min((5.17,14.85),key=lambda d: abs(distance-d)) else -1)
        return ("screen", [p.y, p.z, p.x+face*.018], face)
    if name.startswith(("Yellow door leaf with opening", "Door seal", "Clear oval door glass",
                        "Metal door threshold", "Door glazing safety mark")):
        if name.startswith("Door glazing safety mark"):
            return None
        bounds = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        z = (min(v.x for v in bounds)+max(v.x for v in bounds))/2
        y = sum(v.y for v in bounds)/8
        nose = -39.11+.384 if direction>0 else -.384
        distance = (z-nose)*direction
        opening = min((4.16,13.58),key=lambda d: abs(d-distance))
        leaf = direction*(1 if distance>opening else -1)
        if name.startswith("Door seal") and abs(distance-opening)>.71:
            return ("fixed",)
        return ("door", int(y>0), opening, leaf)
    if name.startswith(("Lamp optic", "Head or tail lamp reflector")):
        return ("lamp",)
    return ("fixed",)

def collect(objects, direction, center):
    groups = collections.defaultdict(dict)
    markers = []
    for obj in objects:
        if obj.type not in ("MESH","CURVE","FONT"):
            continue
        key = category(obj,direction)
        if key is None:
            continue
        if key[0]=="screen":
            _,p,face = key
            p[2] -= center
            markers.append({"name": "screen", "translation": p, "extras": {"facing": face}})
            continue
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        if not mesh or not mesh.materials:
            evaluated.to_mesh_clear()
            continue
        # Dissolve dense grids on flat sheets while keeping section contours.
        bmesh_obj = bmesh.new()
        bmesh_obj.from_mesh(mesh)
        if len(mesh.vertices)>240 and obj.type=="MESH":
            bmesh.ops.dissolve_limit(bmesh_obj,angle_limit=.014,
                                    verts=list(bmesh_obj.verts),edges=list(bmesh_obj.edges),delimit={"MATERIAL"})
            bmesh_obj.to_mesh(mesh)
            mesh.update()
        bmesh_obj.free()
        mesh.calc_loop_triangles()
        normals = mesh.corner_normals
        transform = evaluated.matrix_world
        normal_matrix = transform.to_3x3().inverted_safe().transposed()
        vertices = {}
        for triangle in mesh.loop_triangles:
            mat = material(mesh.materials[triangle.material_index])
            pos,norm,indices = groups[key].setdefault(mat,(array("f"),array("f"),array("I")))
            for i,loop in zip(triangle.vertices,triangle.loops):
                n = (normal_matrix @ normals[loop].vector).normalized()
                ident = (i,mat,*(round(c,4) for c in n))
                index = vertices.get(ident)
                if index is None:
                    p = transform @ mesh.vertices[i].co
                    index = vertices[ident] = len(pos)//3
                    pos.extend((p.y,p.z,p.x-center))
                    norm.extend((n.y,n.z,n.x))
                indices.append(index)
        evaluated.to_mesh_clear()
    return groups,markers

def append_node(name,objects,direction,center):
    root = len(data["nodes"])
    node = {"name":name,"children":[]}
    data["nodes"].append(node)
    data["scenes"][0]["nodes"].append(root)
    groups,markers = collect(objects,direction,center)
    plinths = [o.matrix_world.translation.x for o in objects if o.name.startswith("Heater plinth")]
    if plinths:
        seats = []
        for obj in objects:
            if not obj.name.startswith("Blue moquette seat cushion"):
                continue
            p = obj.matrix_world.translation
            base = min(plinths, key=lambda x: abs(x-p.x))
            seats.append({"x":p.y, "y":p.z + .051, "z":p.x-center,
                          "yaw":0 if p.x>base else 3.141592653589793, "floorY":1})
        node["extras"] = {"seatAnchors":seats}
    for category,parts in groups.items():
        primitives = []
        for mat,(pos,norm,index) in parts.items():
            primitives.append({"material":mat,"indices":accessor(index,"SCALAR",5125),
                               "attributes":{"POSITION":accessor(pos,"VEC3",5126,True),
                                             "NORMAL":accessor(norm,"VEC3",5126)}})
        extras = {"slideDirection":category[-1]} if category[0]=="door" else {}
        node["children"].append(len(data["nodes"]))
        data["nodes"].append({"name":category[0],"mesh":len(data["meshes"]),"extras":extras})
        data["meshes"].append({"primitives":primitives})
    for marker in markers:
        node["children"].append(len(data["nodes"]))
        data["nodes"].append(marker)

for idx, direction in enumerate((1,-1)):
    car = unit.children[idx]
    pivot = next(o for o in car.objects if o.type=="EMPTY" and "placement origin" in o.name)
    equipment = [o for o in unit.objects if o.matrix_world.translation.x > -39.11/2] if idx else []
    append_node("car"+str(idx),[*car.all_objects,*equipment],direction,pivot.matrix_world.translation.x)
append_node("gangway",unit.children[2].all_objects,1,-39.11/2)
data["buffers"].append({"byteLength":len(payload)})
encoded = json.dumps(data,separators=(",",":")).encode()
encoded += b" "*(-len(encoded)%4)
payload.extend(b"\0"*(-len(payload)%4))
output.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(encoded)+len(payload))+
                   struct.pack("<I4s",len(encoded),b"JSON")+encoded+
                   struct.pack("<I4s",len(payload),b"BIN\0")+payload)
print(output, len(payload), "bytes")
