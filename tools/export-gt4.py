"""Export the open GT4 source scene to GLB. Pass the output path after "--"."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from vehicle_gltf_export import VehicleGltf, orientation


def category(obj):
    if obj.name.startswith(("Route 23", "Destination header", "Destination subline")):
        return None
    if obj.parent and obj.parent.name.startswith("Door leaf hinge"):
        return "door", obj.parent.name
    if obj.name.startswith(("Destination blind frame", "Black cloth destination blind")):
        return "cabShell",
    return "body",


gltf = VehicleGltf(lambda name: .19 if name.startswith("26 · Clear") else None)
vehicle = next(c for c in bpy.context.scene.collection.children if c.name.startswith("SSB 401"))
objects = sorted(vehicle.all_objects, key=lambda obj: obj.name)
for end, center in [("rear", -5), ("front", 5)]:
    section = next(obj for obj in objects if obj.name.startswith(end.title() + " section"))
    parts = list(section.children_recursive)
    if end == "rear":
        # The bellows overlap both half bodies across the articulation.
        parts.extend(o for o in objects if o.name.startswith(
            ("Rubber gangway", "Gangway steel portal", "Articulation bridge plate", "GT4 underfloor")
        ))
    origin = (center, 0, 0)
    node = gltf.add_root(end, center)
    seats = []
    for obj in parts:
        if not obj.name.startswith("Red leatherette seat cushion"):
            continue
        x, y, z = orientation(obj.matrix_world.translation, origin)
        width = max(v.co.y for v in obj.data.vertices)
        offsets = (-width / 2, width / 2) if width > .3 else (0,)
        seats.extend(dict(x=x + dx, y=y + .0515, z=z, yaw=3.141593, floorY=.842)
                     for dx in offsets)
    node["extras"]["seatAnchors"] = seats

    def mesh_origin(key):
        return bpy.data.objects[key[1]].matrix_world.translation if key[0] == "door" else origin

    for key, meshes in gltf.collect(sorted(parts, key=lambda obj: obj.name), category, mesh_origin).items():
        child = {"name": key[0]}
        if key[0] == "door":
            hinge = bpy.data.objects[key[1]]
            child["translation"] = orientation(hinge.matrix_world.translation, origin)
            driver = hinge.animation_data.drivers[0].driver
            child["extras"] = {"swingRadians": float(driver.expression.split("*")[0])}
        gltf.add_mesh(node, child, meshes)

gltf.write(Path(sys.argv[sys.argv.index("--") + 1]))
