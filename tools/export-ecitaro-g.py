"""Export the eCitaro G from the open blender/vehicles/ssb-ecitaro-g.blend file.

Pass the raw GLB path after "--", then use tools/pack-dt812.mjs to gzip it.
"""

import bpy
import math
import sys
from pathlib import Path
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from vehicle_gltf_export import VehicleGltf, orientation

output = Path(sys.argv[-1]) if "--" in sys.argv else Path("/tmp/ecitaro-g.glb")
bus = bpy.data.collections["SSB 7571 · articulated bus"]
gltf = VehicleGltf({
    "Tinted saloon glass": .27,
    "Laminated windshield": .16,
    "Clear driver splash screen": .08,
}.get)

# Distances in the Blender source coordinate system. The door hinge offsets
# remain independent of section pivots so each leaf rotates at its jamb.
HALF_LENGTH = 9.0625
JOINT_X = -1.52
JOINT_HALF_LENGTH = .44
REAR_CENTER = (-HALF_LENGTH + JOINT_X - JOINT_HALF_LENGTH) / 2
FRONT_CENTER = (HALF_LENGTH + JOINT_X + JOINT_HALF_LENGTH) / 2


def subcollection(prefix):
    return next(c for c in bus.children if c.name.startswith(prefix))


def category(obj):
    if obj.name.startswith(("Passenger display", "Front amber service display", "Rear service display")):
        return None
    if obj.parent and obj.parent.name.startswith("Door ") and "open" in obj.parent:
        return "door", obj.parent.name
    return "fixed",


def seat_anchors(objects, center):
    pans = [o.matrix_world.translation.copy() for o in objects if o.name.startswith("Black molded seat pan")]
    seats = []
    for obj in objects:
        if not obj.name.startswith("Blue checkered cushion"):
            continue
        p = obj.matrix_world.translation
        pan = min(pans, key=lambda a: (a.x-p.x)**2 + (a.y-p.y)**2)
        yaw = 0 if p.x > pan.x else math.pi
        seats.append({"x": p.y, "y": p.z + .041, "z": p.x-center,
                      "yaw": yaw, "floorY": p.z - .451})
    return seats


def append_displays(node, objects, center):
    for obj in objects:
        if obj.name.startswith("Overhead passenger information display"):
            p = obj.matrix_world.translation
            for facing in (-1, 1):
                gltf.attach(node, {
                    "name": "screen",
                    "translation": [p.y, p.z, p.x - center + facing * .079],
                    "extras": {"facing": facing, "width": .93, "height": .180},
                })
        elif obj.name.startswith(("Front amber service display", "Rear service display")):
            front = obj.name.startswith("Front")
            gltf.attach(node, {
                "name": "cabSign",
                "translation": orientation(obj.matrix_world.translation, (center, 0, 0)),
                "extras": {"facing": 1 if front else -1,
                           "width": 1.59 if front else .94, "height": .204 if front else .134},
            })


def append_root(name, objects, center, car=False):
    objects = sorted(objects, key=lambda o: o.name)
    node = gltf.add_root(name, center)
    if car:
        node["extras"]["seatAnchors"] = seat_anchors(objects, center)
        append_displays(node, objects, center)

    def mesh_origin(key):
        if key[0] == "door":
            return bpy.data.objects[key[1]].matrix_world.translation
        return center, 0, 0

    groups = gltf.collect(objects, category, mesh_origin)
    for key, parts in groups.items():
        mesh_node = {"name": key[0]}
        if key[0] == "door":
            hinge = bpy.data.objects[key[1]]
            rotation = next(driver for driver in hinge.animation_data.drivers
                            if driver.data_path == "rotation_euler" and driver.array_index == 2)
            swing = float(rotation.driver.expression.split("*", 1)[0])
            mesh_node["translation"] = orientation(hinge.matrix_world.translation, (center, 0, 0))
            mesh_node["extras"] = {"swingRadians": swing}
        gltf.add_mesh(node, mesh_node, parts)


front_wheels = []
rear_wheels = []
for obj in subcollection("04 ·").all_objects:
    center_x = sum((obj.matrix_world @ Vector(p)).x for p in obj.bound_box) / 8
    (front_wheels if center_x > JOINT_X else rear_wheels).append(obj)

append_root("car0", [*subcollection("03 ·").all_objects, *rear_wheels], REAR_CENTER, car=True)
append_root("car1", [*subcollection("01 ·").all_objects, *front_wheels], FRONT_CENTER, car=True)
append_root("gangway0", subcollection("02 ·").all_objects, JOINT_X)
gltf.write(output)
