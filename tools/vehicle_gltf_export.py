"""Shared minimal GLB writer for the articulated Blender vehicle exporters."""

import bpy
import bmesh
import collections
import json
import struct
from array import array


def orientation(position, origin=(0, 0, 0)):
    # Blender X is longitudinal, Three.js Z is longitudinal.
    return [position[1] - origin[1], position[2] - origin[2], position[0] - origin[0]]


class VehicleGltf:
    def __init__(self, alpha, transform=orientation):
        self.alpha = alpha
        self.transform = transform
        self.deps = bpy.context.evaluated_depsgraph_get()
        self.data = {
            "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}],
            "nodes": [], "meshes": [], "accessors": [], "bufferViews": [],
            "buffers": [], "materials": [],
        }
        self.payload = bytearray()
        self.palette = {}

    def accessor(self, values, kind, component, extrema=False):
        offset = len(self.payload)
        self.payload.extend(values.tobytes())
        view = len(self.data["bufferViews"])
        self.data["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(self.payload) - offset})
        stride = 3 if kind == "VEC3" else 1
        entry = {"bufferView": view, "componentType": component, "count": len(values) // stride, "type": kind}
        if extrema:
            components = [values[axis::stride] for axis in range(stride)]
            entry["min"] = [min(component) for component in components]
            entry["max"] = [max(component) for component in components]
        self.data["accessors"].append(entry)
        return len(self.data["accessors"]) - 1

    def material(self, mat):
        if mat.name in self.palette:
            return self.palette[mat.name]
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
        alpha = self.alpha(mat.name)
        if alpha is not None:
            item["alphaMode"] = "BLEND"
            base_color[3] = alpha
        if shader:
            level = shader.inputs["Emission Strength"].default_value
            emission = shader.inputs["Emission Color"].default_value
            if level > 0:
                item["emissiveFactor"] = [min(1.0, c * level) for c in emission[:3]]
        self.palette[mat.name] = len(self.data["materials"])
        self.data["materials"].append(item)
        return self.palette[mat.name]

    def collect(self, objects, object_group, origin):
        groups = collections.defaultdict(dict)
        for obj in objects:
            if obj.type not in ("MESH", "CURVE", "FONT"):
                continue
            key = object_group(obj)
            if key is None:
                continue
            evaluated = obj.evaluated_get(self.deps)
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
            group_origin = origin(key)
            for triangle in mesh.loop_triangles:
                mat = self.material(mesh.materials[triangle.material_index])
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
                        positions.extend(self.transform(p, group_origin))
                        output_normals.extend(self.transform(n))
                    indices.append(index)
            evaluated.to_mesh_clear()
        return groups

    def attach(self, parent, node):
        parent["children"].append(len(self.data["nodes"]))
        self.data["nodes"].append(node)

    def add_root(self, name, center):
        index = len(self.data["nodes"])
        node = {"name": name, "children": [], "extras": {"centerOffsetM": center}}
        self.data["nodes"].append(node)
        self.data["scenes"][0]["nodes"].append(index)
        return node

    def add_mesh(self, parent, node, parts):
        primitives = []
        for mat, (positions, normals, indices) in parts.items():
            primitives.append({
                "material": mat, "indices": self.accessor(indices, "SCALAR", 5125),
                "attributes": {"POSITION": self.accessor(positions, "VEC3", 5126, True),
                               "NORMAL": self.accessor(normals, "VEC3", 5126)},
            })
        node["mesh"] = len(self.data["meshes"])
        self.attach(parent, node)
        self.data["meshes"].append({"primitives": primitives})

    def write(self, output):
        self.data["buffers"].append({"byteLength": len(self.payload)})
        encoded = json.dumps(self.data, separators=(",", ":")).encode()
        encoded += b" " * (-len(encoded) % 4)
        output.write_bytes(
            struct.pack("<4sII", b"glTF", 2, 28 + len(encoded) + len(self.payload)) +
            struct.pack("<I4s", len(encoded), b"JSON") + encoded +
            struct.pack("<I4s", len(self.payload), b"BIN\0") + self.payload
        )
        print(output, len(self.payload), "bytes")
