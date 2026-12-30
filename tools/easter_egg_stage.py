"""Shared stage for the Easter-egg models: own scene next to whatever is open, cameras, preview renders, saving."""
import bpy
import importlib.util
from pathlib import Path
from mathutils import Vector as V

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    "a builder script as a module; its file name has dashes"
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), ROOT / f'tools/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Stage:
    "with Stage('name') as s: … builds into a scene of its own and gives the window back afterwards"

    def __init__(self, name):
        self.name = 'Easter egg · ' + name

    def __enter__(self):
        self.window = bpy.context.window
        self.before = self.window.scene if self.window else None
        old = bpy.data.scenes.get(self.name)
        if old:  # an earlier build of this same model
            if self.before == old:
                self.before = next(s for s in bpy.data.scenes if s != old)
                self.window.scene = self.before
            things = list(old.collection.all_objects)
            data = {o.data for o in things if o.data}
            used = {s.material for o in things for s in o.material_slots if s.material}
            for o in things:
                bpy.data.objects.remove(o)
            bpy.data.batch_remove([d for d in data if not d.users])
            bpy.data.batch_remove([m for m in used if not m.users])  # else the next build would reuse old colours
            for c in list(old.collection.children_recursive):
                bpy.data.collections.remove(c)
            bpy.data.scenes.remove(old)
        self.scene = bpy.data.scenes.new(self.name)
        if self.window:
            self.window.scene = self.scene
        self.scene.unit_settings.system = 'METRIC'
        return self

    def __exit__(self, *error):
        if self.window and self.before:
            self.window.scene = self.before

    def collection(self, name):
        c = bpy.data.collections.new(name)
        self.scene.collection.children.link(c)
        return c

    def studio(self, cameras, sky=(.75, .82, .9), strength=.7, lights=(), sun=None, samples=32, size=(1280, 800)):
        s, c = self.scene, self.collection('Presentation only · light')
        for name, eye, to, lens in cameras:
            data = bpy.data.cameras.new(name)
            data.lens, data.clip_end = lens, 3000
            o = bpy.data.objects.new(name, data)
            o.location, o.rotation_euler = eye, (V(to) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
            c.objects.link(o)
            s.camera = s.camera or o
        for loc, energy, area, to in lights:
            data = bpy.data.lights.new('Softbox', 'AREA')
            data.energy, data.size = energy, area
            o = bpy.data.objects.new('Softbox', data)
            o.location, o.rotation_euler = loc, (V(to) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
            c.objects.link(o)
        if sun:
            data = bpy.data.lights.new('Sun', 'SUN')
            data.energy, data.angle = sun[0], .01
            o = bpy.data.objects.new('Sun', data)
            o.rotation_euler = sun[1]
            c.objects.link(o)
        w = s.world = bpy.data.worlds.new(self.name + ' sky')
        w.use_nodes = True
        b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        b.inputs['Color'].default_value, b.inputs['Strength'].default_value = (*sky, 1), strength
        s.render.engine = 'CYCLES'
        s.cycles.samples, s.cycles.use_denoising = samples, True
        s.render.resolution_x, s.render.resolution_y = size
        s.view_settings.view_transform = 'AgX'


def triangles(scene, skip='Presentation'):
    hidden = {o for c in scene.collection.children_recursive if c.name.startswith(skip) for o in c.all_objects}
    return sum(len(p.vertices) - 2 for o in scene.objects if o.type == 'MESH' and o not in hidden for p in o.data.polygons)


def shoot(name, folder, cameras=None, size=(1000, 625), samples=16):
    "renders each camera of a scene to a file without touching the window"
    s = bpy.data.scenes['Easter egg · ' + name]
    keep = s.camera, s.render.filepath, s.render.resolution_x, s.render.resolution_y, s.cycles.samples
    s.render.resolution_x, s.render.resolution_y = size
    s.cycles.samples = samples
    for o in [o for o in s.objects if o.type == 'CAMERA' and (not cameras or any(k in o.name for k in cameras))]:
        s.camera = o
        s.render.filepath = f'{folder}/{o.name.split(".")[0].replace(" ", "-")}.png'
        bpy.ops.render.render(write_still=True, scene=s.name)
        print(s.render.filepath)
    s.camera, s.render.filepath, s.render.resolution_x, s.render.resolution_y, s.cycles.samples = keep


def save(name, file):
    "only this scene goes into the file, whatever else is open"
    path = ROOT / 'blender/easter-eggs' / file
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(path), {bpy.data.scenes['Easter egg · ' + name]}, fake_user=False, compress=True)
    print('saved', path)
