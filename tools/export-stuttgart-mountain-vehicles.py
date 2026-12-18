"""Export Zacke or Seilbahn with its source .blend open.

Pass the model name ('zacke' or 'seilbahn') and the raw GLB path after "--".
Pack the result with tools/pack-dt812.mjs.
"""

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from vehicle_gltf_export import VehicleGltf, orientation

kind, destination = sys.argv[sys.argv.index("--") + 1:]
pitch = math.atan(.282)


def zacke_coordinates(point, origin=(0, 0, 0)):
    x, y, z = orientation(point, origin)
    return [-x, y, -z]


def seilbahn_coordinates(point, origin=(0, 0, 0)):
    x, y, z = orientation(point, origin)
    # The source sits on a 28.2% incline; the simulator applies track pitch.
    return [x, y * math.cos(pitch) - z * math.sin(pitch),
            z * math.cos(pitch) + y * math.sin(pitch)]


def alpha(name):
    if name.startswith(("Passenger windows", "Cab windscreen", "Clear glass")):
        return .25
    return None


def collection(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix))


def category(obj):
    name = obj.name
    if name.startswith(("Line 10 destination LED", "Screen route", "Screen destination", "Upcoming stop",
                        "Blue header", "Route label box")):
        return None
    if name.startswith("Backlit LCD screen") and obj.data.materials[0].name.startswith("LCD · blue"):
        return None
    if obj.parent and "open" in obj.parent:
        return "door", obj.parent.name
    if name.startswith(("Continuous single-car side shell", "Continuous raked teak shell",
                        "Triple-window teak observation end")):
        return "coachwork",
    if name.startswith(("Destination sign backing",)):
        return "cabShell",
    return "fixed",


def append_car(name, objects, center=0):
    objects = sorted(objects, key=lambda obj: obj.name)
    origin = (center, 0, 0)
    node = gltf.add_root(name, transform(origin)[2])
    if name == "railcar":
        pans = [o.location for o in objects if o.name.startswith("Cream molded seat pan")]
        seats = []
        for obj in objects:
            if obj.name.startswith("Blue woven seat cushion"):
                p = obj.location
                pan = min(pans, key=lambda q: (p-q).length_squared)
                x, y, z = transform(p)
                seats.append(dict(x=x, y=y+.0425, z=z, yaw=0 if p.x < pan.x else math.pi, floorY=y-.488))
            elif obj.name.startswith("Twin LCD overhead housing"):
                p = obj.matrix_world.translation
                for facing in (-1, 1):
                    gltf.attach(node, {
                        "name": "screen",
                        "translation": [-facing*.335, 2.957, -p.x+facing*.111],
                        "extras": {"facing": facing, "width": .53, "height": .229},
                    })
        node["extras"]["seatAnchors"] = seats
    elif name == "funicular":
        seats = []
        for obj in objects:
            if not obj.name.startswith("Mahogany bench recessed plinth"):
                continue
            p = obj.location
            facing = 1 if p.x < min((-3.23, 0, 3.23), key=lambda x: abs(p.x-x)) else -1
            for offset in (-.15, .15):
                x, y, z = transform((p.x+.025*facing, p.y+offset, p.z+.270))
                _, floor_y, _ = transform((p.x, p.y+offset, p.z-.204))
                seats.append(dict(x=x, y=y, z=z, yaw=0 if facing > 0 else math.pi, floorY=floor_y))
        node["extras"]["seatAnchors"] = seats

    def mesh_origin(key):
        return bpy.data.objects[key[1]].matrix_world.translation if key[0] == "door" else origin

    for key, parts in gltf.collect(objects, category, mesh_origin).items():
        mesh_node = {"name": key[0]}
        if key[0] == "door":
            hinge = bpy.data.objects[key[1]]
            mesh_node["translation"] = transform(hinge.matrix_world.translation, origin)
            drivers = hinge.animation_data.drivers
            if kind == "zacke":
                sign = float(next(fc for fc in drivers if fc.array_index == 0).driver.expression.split("*")[0])
                mesh_node["extras"] = {"direction": -1 if sign > 0 else 1,
                                       "slideOutM": math.copysign(.095, mesh_node["translation"][0])}
            else:
                radians = float(drivers[0].driver.expression.split("*")[0])
                mesh_node["extras"] = {"swingRadians": radians}
        gltf.add_mesh(node, mesh_node, parts)


if kind == "zacke":
    transform = zacke_coordinates
    gltf = VehicleGltf(alpha, transform)
    append_car("railcar", collection("01 · ZT 4.2").all_objects)
    wagon = collection("02 · Steck")
    center = next(obj.location.x for obj in wagon.objects if obj.type == "EMPTY")
    append_car("bicycleWagon", wagon.all_objects, center)
elif kind == "seilbahn":
    transform = seilbahn_coordinates
    gltf = VehicleGltf(alpha, transform)
    append_car("funicular", collection("Wagen 2 ·").all_objects)
else:
    raise ValueError(f"Unknown Stuttgart mountain vehicle {kind}")

gltf.write(Path(destination))
