"""Export the Stuttgart BR 430 asset from the open blender/vehicles/db-br430-stuttgart.blend.

Run with Blender in background mode and pass the raw GLB path after "--".
Pass that GLB and the destination gzip path to tools/pack-dt812.mjs.
The asset uses metres and maps Blender X to Three.js Z, Y to X, and Z to Y.
"""
import bpy
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vehicle_gltf_export import VehicleGltf

scene = bpy.context.scene
train = next(c for c in scene.collection.children if c.name == "BR 430 · exterior")
output = Path(sys.argv[-1]) if "--" in sys.argv else Path("/tmp/br430.glb")
gltf = VehicleGltf(lambda name: (.20 if "saloon" in name else .14) if name.startswith("Glazing •") else None)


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


def append_root(name, objects, center, car=False, cab_end=0):
    objects = sorted(objects, key=lambda o: o.name)
    node = gltf.add_root(name, center)
    if car:
        node["extras"]["seatAnchors"] = seat_anchors(objects, center)
        for obj in objects:
            if obj.name.startswith("Passenger information LCD housing"):
                p = obj.matrix_world.translation
                for facing in (-1, 1):
                    gltf.attach(node, {
                        "name": "screen",
                        "translation": [p.y, p.z + .001, p.x - center + facing * .066],
                        "extras": {"facing": facing},
                    })
        if cab_end:
            gltf.attach(node, {
                "name": "cabSign",
                "translation": [0, 3.354, cab_end * 33.01 - center],
                "extras": {"facing": cab_end, "tilt": -.47},
            })
    groups = gltf.collect(objects, category, lambda key: (center, 0, 0))
    for key, parts in groups.items():
        extras = {}
        if key[0] == "door":
            pivot = bpy.data.objects[key[1]]
            extras = {"slideDirection": -1 if pivot.name.endswith(" a") else 1,
                      "side": 1 if pivot.matrix_world.translation.y > 0 else -1}
        gltf.add_mesh(node, {"name": key[0], "extras": extras}, parts)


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

gltf.write(output)
