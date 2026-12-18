"""Export the fitted CITYLINK or Mireo scene to a raw GLB.

Run in Blender with the corresponding .blend open. Pass citylink or mireo
and an output path after "--", then use tools/pack-dt812.mjs.
"""

import math
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from vehicle_gltf_export import VehicleGltf, orientation

kind, destination = sys.argv[sys.argv.index("--") + 1:]
if kind not in ("citylink", "mireo"):
    raise ValueError(f"Unknown vehicle: {kind}")
citylink = kind == "citylink"
centers = (-12.17, 0, 12.17) if citylink else (-20.45, 0, 20.45)
joints = (-5.69, 5.69) if citylink else (-10, 10)
board_doors = ([-11.168, -7.956], [], [7.956, 11.168]) if citylink else ([-26.8, -14.1], [-5.9, 5.9], [14.1, 26.8])
source = next(c for c in bpy.context.scene.collection.children
              if c.name.startswith("AVG 401 · editable" if citylink else "Mireo | three-car unit"))
gltf = VehicleGltf(lambda name: .32 if name.startswith(("Smoke-", "Smoke tinted", "Solar control")) else None)


def base_name(obj):
    return re.sub(r"\.\d+$", "", obj.name)


def bounds_center(obj):
    points = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
    return tuple((min(p[i] for p in points) + max(p[i] for p in points)) * .5 for i in range(3))


def car_index(x):
    return int(x >= joints[0]) + int(x >= joints[1])


car_objects = [[], [], []]
joint_objects = [[], []]
gangway_collection = next((c for c in source.children_recursive if c.name.startswith("Walk-through articulation")), None)
gangway_liners = set(gangway_collection.objects) if gangway_collection else set()
for col in source.children:
    for obj in col.all_objects:
        if obj.type not in ("MESH", "CURVE", "FONT"):
            continue
        x, _, _ = bounds_center(obj)
        if col.name.startswith("04") and (citylink or abs(abs(x)-10) < 2):
            joint_objects[int(x > 0)].append(obj)
        elif obj in gangway_liners:
            joint_objects[int(x > 0)].append(obj)
        else:
            car_objects[car_index(x)].append(obj)


def add_marker(root, name, point, center, width, height, facing, tilt=0):
    gltf.attach(root, {
        "name": name, "translation": orientation(point, (center, 0, 0)),
        "extras": dict(width=width, height=height, facing=facing, tilt=tilt),
    })


def category(obj, index):
    name = base_name(obj)
    if citylink:
        if obj.parent and "open" in obj.parent:
            return ("door", obj.parent.name)
        if name in ("Cab destination readout", "Passenger information LCD", "Passenger information route header",
                    "Passenger line label", "Passenger next-stop heading", "Passenger next-stop name"):
            return None
    else:
        if name in ("Return display", "Interior amber display"):
            return None
        if name in ("Yellow door leaf", "Door rubber inset", "Door glazing"):
            x, y, _ = bounds_center(obj)
            station = min(board_doors[index], key=lambda d: abs(d-x))
            return ("door", station, 1 if y>0 else -1, 1 if x>station else -1)
    return ("body",)


def door_info(key):
    if citylink:
        pivot = bpy.data.objects[key[1]]
        origin = tuple(pivot.matrix_world.translation)
        sign = next(fc for fc in pivot.animation_data.drivers if fc.array_index == 0)
        direction = 1 if float(sign.driver.expression.split("*",1)[0]) > 0 else -1
        return origin, direction, math.copysign(.075, origin[1])
    _, station, side, direction = key
    return (station+direction*.384, side*1.459, 0), direction, side*.092


def append_seats(root, objects, center):
    seats = []
    mireo_supports = [o.matrix_world.translation for o in objects if base_name(o) == "Cantilever pedestal"]
    for obj in objects:
        if citylink and base_name(obj) == "Continuous scarlet cushion and backrest":
            points = [obj.matrix_world@v.co for v in obj.data.vertices]
            low, high = min(p.z for p in points), max(p.z for p in points)
            bottom = [p for p in points if p.z < low+.095]
            upper = [p for p in points if p.z > high-.050]
            x = sum(p.x for p in bottom)/len(bottom)
            y = sum(p.y for p in bottom)/len(bottom)
            yaw = 0 if x > sum(p.x for p in upper)/len(upper) else math.pi
            seats.append(dict(x=y, y=low+.037, z=x-center, yaw=yaw, floorY=.55))
        elif not citylink and base_name(obj) == "Seat cushion":
            p = obj.matrix_world.translation
            base = min(mireo_supports,key=lambda pt:(p.x-pt.x)**2+(p.y-pt.y)**2)
            seats.append(dict(x=p.y, y=p.z+.0565, z=p.x-center, yaw=0 if p.x>base.x else math.pi, floorY=1.08))
    root["extras"]["seatAnchors"] = seats


def append_car(index, objects):
    center = centers[index]
    node = gltf.add_root(f"car{index}", center)
    append_seats(node, objects, center)
    facing = 1 if index==2 else -1
    if index != 1:
        if citylink:
            pos = next(o.matrix_world.translation for o in objects if base_name(o) == "Cab destination readout")
            add_marker(node,"cabSign",(pos.x+facing*.008,pos.y,pos.z),center,1.46,.151,facing,-.29)
        else:
            add_marker(node,"cabSign",(facing*33.240,0,3.584),center,1.46,.171,facing,-1.03)
    for obj in objects:
        name = base_name(obj)
        if citylink and name == "Passenger information LCD":
            x,y,z = obj.matrix_world.translation
            f = 1 if y<0 else -1
            add_marker(node,"screen",(x+.009*f,y,z),center,.454,.185,f)
        elif not citylink and name == "Overhead display housing":
            x,y,z = obj.matrix_world.translation
            for f in (-1,1):
                add_marker(node,"screen",(x+.082*f,y,z),center,.73,.147,f)

    for obj in objects:
        if not citylink and base_name(obj) == "Passenger door seals":
            for spline in list(obj.data.splines):
                if len(spline.points) == 2:
                    obj.data.splines.remove(spline)
    bpy.context.view_layer.update()
    origin = (center,0,0)
    groups = gltf.collect(sorted(objects,key=lambda o:o.name),lambda obj:category(obj,index),
                          lambda key:door_info(key)[0] if key[0]=="door" else origin)
    for key,parts in groups.items():
        child = {"name": key[0]}
        if key[0]=="door":
            base,direction,slide_out = door_info(key)
            child.update(translation=orientation(base,origin),extras=dict(direction=direction,slideOutM=slide_out))
        gltf.add_mesh(node,child,parts)


for i,objs in enumerate(car_objects):
    append_car(i,objs)
for i,objs in enumerate(joint_objects):
    x = joints[i]
    node = gltf.add_root(f"gangway{i}",x)
    parts = gltf.collect(sorted(objs,key=lambda o:o.name),lambda obj:"body",lambda key:(x,0,0))
    gltf.add_mesh(node,{"name":"gangwayMesh"},parts["body"])
gltf.write(Path(destination))
