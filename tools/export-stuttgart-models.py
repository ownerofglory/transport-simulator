"""Run Blender in background on Stuttgart.blend with --python this-file -- models.json."""
import bpy
import json
import sys
from pathlib import Path

collections = {
    "bayShutters": "03 Shuttered window - concept",
    "bayShop": "01 Shopfront module - concept",
    "bayChimney": "01 Chimney - concept",
    "bayDormer": "02 Dormer - concept",
    "summer": "01 Small deciduous summer - concept",
    "slender": "03 Slender deciduous - concept",
    "pine": "04 Evergreen - concept",
    "streetTree": "06 Street tree - concept",
    "signal": "01 Vehicle traffic light - concept",
    "lamp": "03 Street lamp - concept",
    "bench": "01 Bench - concept",
    "bin": "02 Litter bin - concept",
    "fountain": "02 Schlossplatz fountain - blockout",
    "fence": "02 Garden fence - concept",
    "guardrail": "01 Pedestrian guardrail - concept",
    "busStop": "05 Stop marker - concept",
    "busShelter": "02 Transit shelter - concept",
    "gabled": "Small Mehrfamilienhaus - batch 27",
    "villa": "1970s Mehrfamilienhaus - batch 28",
    "apartments": "02 Contemporary flat-roof apartments - photo study",
    "white": "01 White gabled apartment complex - photo study",
    "mixed": "01 Mixed-use residential block - concept",
    "flat": "02 Flat roof apartment block",
}

# Reuse one complete assembly from each study, including glazing, railings
# and planter boxes. Select in collection-local coordinates before baking.
def assembly(key, obj):
    x, y, z = obj.location
    if key == "bayGutter":
        return obj.name == "B27 Front gutter"
    if key == "bayPlinth":
        return obj.name == "Base course.001"
    if key == "bayDownpipe":
        return obj.name == "B26 Drain pipe"
    if key == "bayBand":
        return obj.name == "Mixed use floor band"
    if key == "bayWindow":
        return obj.name.startswith("B27 Window") and abs(x + 4.3) < 0.1 and 1 < z < 3
    if key == "bayBalcony":
        return (obj.name.startswith(("B27 Window", "B27 Balcony", "B27 Planter", "B27 Small flower"))
                and abs(x + 4.3) < 1.7 and 1 < z < 3 and y < -4)
    if key == "bayEntrance":
        return obj.name.startswith(("B27 Entry", "B27 Door crossbar", "B27 Canopy metal"))
    if key == "bayRoller":
        return abs(x + 6.1) < 0.1 and 4 < z < 6
    if key == "bayJuliet":
        return abs(x - 31.6) < 0.5 and 3.5 < z < 5.5 and y < -444
    if key == "bayGable":
        return obj.name.startswith("B26 Round gable window") and abs(x + 4) < 0.1
    return True


for key, study in {"bayGutter": "gabled", "bayPlinth": "flat", "bayBand": "mixed", "bayDownpipe": "white",
                   "bayWindow": "gabled", "bayBalcony": "gabled", "bayEntrance": "gabled",
                   "bayRoller": "white", "bayJuliet": "apartments", "bayGable": "white"}.items():
    collections[key] = collections[study]

if "U7 Heumaden" in bpy.data.collections:
    collections = {"heumaden": "U7 Heumaden", "sillenbuch": "U7 Sillenbuch", "silberwald": "U7 Silberwald",
                   "terrace": "U7 Bockelstrasse", "rowHouse": "U7 Heumaden row"}

if "U7 north - modern panel block" in bpy.data.collections:
    collections = {"northModern": "U7 north - modern panel block", "northSlab": "U7 north - Freiberg slab", "northTower": "U7 north - Neugereut tower"}

if "U12 compact gabled house" in bpy.data.collections:
    collections = {"u12House": "U12 compact gabled house", "u12Row": "U12 elongated residential row",
                   "u12Office": "U12 modern office block", "u12Apartment": "U12 stepped apartment block"}

if "Dobel 01 - narrow sandstone bay" in bpy.data.collections:
    collections = {"dobelNarrow": "Dobel 01 - narrow sandstone bay",
                   "dobelBrick": "Dobel 02 - red brick ornate frontage",
                   "dobelLimestone": "Dobel 03 - limestone twin bays",
                   "dobelBroad": "Dobel 04 - broad sandstone block",
                   "olgaeckRibbon": "Olgaeck 01 - ribbon window office",
                   "olgaeckGrid": "Olgaeck 02 - concrete grid block"}

if "Budapester mapped hotel" in bpy.data.collections:
    collections = {"budapesterHotel": "Budapester mapped hotel"}

if "LBBW tower" in bpy.data.collections:
    collections = {"lbbwTower": "LBBW tower"}

if "Adina hotel" in bpy.data.collections:
    collections = {"adinaHotel": "Adina hotel"}

if "Stadtbibliothek structure" in bpy.data.collections:
    collections = {"stuttgartLibrary": "Stadtbibliothek structure", "stuttgartLibraryGlass": "Stadtbibliothek glass"}

# Evaluate the asset scene even when another scene is open in the saved file.
scene = bpy.data.scenes["Scene"]
layer = scene.view_layers[0]
models = {}
with bpy.context.temp_override(scene=scene, view_layer=layer):
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    for key, name in collections.items():
        vertices, triangles = [], []
        for obj in bpy.data.collections[name].all_objects:
            if obj.type not in {"MESH", "FONT"} or obj.hide_render or not assembly(key, obj):
                continue
            evaluated = obj.evaluated_get(deps)
            mesh = evaluated.to_mesh()
            offset = len(vertices)
            for vertex in mesh.vertices:
                x, y, z = evaluated.matrix_world @ vertex.co
                vertices.append((x, z, -y))
            mesh.calc_loop_triangles()
            for tri in mesh.loop_triangles:
                mat = mesh.materials[tri.material_index] if mesh.materials else None
                color = mat.diffuse_color[:3] if mat else (0.5, 0.5, 0.5)
                if mat and mat.node_tree:
                    shader = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if shader:
                        color = shader.inputs['Base Color'].default_value[:3]
                # The simulator's bright outdoor fill otherwise washes out the glass.
                if key.startswith("bay") and any(label in obj.name.lower() for label in ("pane", "glazing", "window glass")):
                    color = [v * 0.44 for v in color]
                if key == 'signal' and obj.name.startswith('Signal lens') and obj.name != 'Signal lens':
                    color = [v * 0.08 for v in color]
                rgb = sum(round(min(1, max(0, v)) * 255) << (16 - 8*i) for i, v in enumerate(color))
                triangles.extend([*(offset + i for i in tri.vertices), rgb])
            evaluated.to_mesh_clear()
        lo, hi = list(map(min, zip(*vertices))), list(map(max, zip(*vertices)))
        size = [round(b-a, 3) for a, b in zip(lo, hi)]
        origin = [(a+b)/2 for a, b in zip(lo, hi)]
        origin[1] = lo[1]
        if key.startswith('stuttgartLibrary'):
            origin = [0, 0, 0]
        if key == 'budapesterHotel':
            origin[1] = 0  # Its footing reaches below the street.
        print(key, size, len(triangles)//4, len(set(triangles[3::4])))
        assert max(size) < 80 and min(size) > 0
        models[key] = dict(size=size, triangles=triangles,
                           mm=[round((p[i]-origin[i])*1000) for p in vertices for i in range(3)])
Path(sys.argv[-1]).write_text(json.dumps(models, separators=(',', ':')))
