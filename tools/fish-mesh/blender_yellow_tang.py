import math
import os
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "dist", "fish-mesh", "blender")
DOCS = os.path.join(ROOT, "docs", "devlog")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x = 110
scene.render.resolution_y = 80
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.035, 0.07, 0.12, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35


def material(name, color, alpha=1.0, roughness=0.4, subsurface=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, alpha)
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Subsurface Weight"].default_value = subsurface
    return mat


def body_material():
    mat = material("tang_scales", (0.92, 0.73, 0.02), roughness=0.32, subsurface=0.045)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 65
    noise.inputs["Detail"].default_value = 2
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.82, 0.58, 0.01, 1)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (0.96, 0.78, 0.025, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.005
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


BODY = body_material()
YELLOW = material("fin_yellow", (0.88, 0.65, 0.018), 0.78, 0.38, 0.06)
STOCK = material("tail_stock", (0.82, 0.59, 0.015), roughness=0.36, subsurface=0.035)
PECT = material("pectoral", (0.88, 0.69, 0.055), 0.52, 0.32, 0.08)
WHITE = material("scalpel", (0.9, 0.94, 0.8), roughness=0.3)
GOLD = material("iris", (0.65, 0.43, 0.025), roughness=0.25)
BLACK = material("pupil", (0.006, 0.008, 0.012), roughness=0.16)
CATCH = material("catchlight", (0.95, 0.98, 1.0), roughness=0.1)
for mat in (YELLOW, PECT):
    mat.node_tree.nodes["Principled BSDF"].inputs["Normal"].default_value = (0, 0, 1)


def finish(obj, mat, parent=None):
    obj.data.materials.append(mat)
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def sphere(name, loc, scale, mat, parent=None, segments=40, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, parent)


def mesh_part(name, verts, faces, mat, parent=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat in (YELLOW, PECT):
        obj.visible_shadow = False
    return finish(obj, mat, parent)


root = bpy.data.objects.new("tang_root", None)
bpy.context.collection.objects.link(root)
body = sphere("body", (0, 0, 0), (1.15, 0.72, 0.28), BODY, root, 56, 32)
sphere("snout", (1.02, -0.06, 0), (0.25, 0.17, 0.15), BODY, root)
tail_root = bpy.data.objects.new("tail_pivot", None)
bpy.context.collection.objects.link(tail_root)
tail_root.parent = root
sphere("tail_stock", (-1.12, 0, 0), (0.28, 0.13, 0.11), STOCK, tail_root)
mesh_part("tail_fin", [(-1.32, 0, 0), (-1.82, 0.52, 0), (-1.67, 0, 0), (-1.82, -0.52, 0)], [(0, 1, 2), (0, 2, 3)], YELLOW, tail_root)
for sign in (1, -1):
    xs = [-0.92, -0.65, -0.36, -0.06, 0.24, 0.54, 0.82]
    for i in range(len(xs) - 1):
        verts = []
        for j, x in enumerate((xs[i], xs[i + 1])):
            y = sign * 0.66 * math.sqrt(max(0, 1 - (x / 1.15) ** 2))
            verts.extend([(x, y, 0), (x, y + sign * 0.34 * (1 - abs(x)), 0.015)])
        mesh_part(("dorsal" if sign == 1 else "anal") + str(i), verts, [(0, 1, 3), (1, 2, 3)], YELLOW, root)
for sign in (-1, 1):
    mesh_part("pectoral" + str(sign), [(0.55, 0.02, sign * 0.27), (-0.02, -0.24, sign * 0.42), (0.34, -0.46, sign * 0.34)], [(0, 1, 2)], PECT, root)
    sphere("iris" + str(sign), (0.78, 0.24, sign * 0.225), (0.105, 0.105, 0.055), GOLD, root, 32, 20)
    sphere("pupil" + str(sign), (0.79, 0.24, sign * 0.265), (0.065, 0.065, 0.035), BLACK, root, 28, 16)
    sphere("catchlight" + str(sign), (0.81, 0.27, sign * 0.292), (0.020, 0.020, 0.012), CATCH, root, 16, 10)
mesh_part("scalpel", [(-1.02, 0.03, 0.12), (-1.10, 0.10, 0.14), (-1.08, -0.08, 0.14)], [(0, 1, 2)], WHITE, root)

body.shape_key_add(name="Basis")
for name, sign in (("swim_left", -1), ("swim_right", 1)):
    key = body.shape_key_add(name=name)
    for v in key.data:
        t = max(0, min(1, (1.15 - v.co.x) / 2.3))
        v.co.z += sign * 0.12 * t ** 1.7 * math.sin(-2.4 * (v.co.x + 1.15))

bpy.ops.object.camera_add(location=(0, 0, 6))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 3.8
scene.camera.rotation_euler = (0, 0, 0)


def area(name, loc, energy, color, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.data.energy = energy
    obj.data.color = color
    obj.data.shape = "DISK"
    obj.data.size = size
    obj.rotation_euler = (Vector((0, 0, 0)) - obj.location).to_track_quat("-Z", "Y").to_euler()


area("key", (-3, 4, 5), 320, (1.0, 0.91, 0.78), 4)
area("fill", (3, -1, 2), 100, (0.36, 0.58, 1.0), 5)
area("rim", (0, 3, -2), 140, (0.55, 0.72, 1.0), 3)


def render(name, yaw, phase):
    root.rotation_euler[1] = yaw
    body.data.shape_keys.key_blocks["swim_left"].value = 0.5 + 0.5 * math.sin(phase)
    body.data.shape_keys.key_blocks["swim_right"].value = 0.5 - 0.5 * math.sin(phase)
    tail_root.rotation_euler[1] = 0.16 * math.sin(phase - 0.4)
    for obj in root.children:
        if obj.name.startswith("pectoral"):
            obj.rotation_euler[0] = 0.25 * math.sin(phase * 2)
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    return scene.render.filepath


for name, yaw in (("side", 0), ("quarter", -math.pi / 4), ("front", -math.pi / 2)):
    render(name, yaw, 0.35)
turn = []
for i in range(8):
    turn.append(render(f"turn_{i}", -math.pi / 2 * i / 7, 0.35 + i * 0.35))
print("Blender POC rendered side, quarter, front, and 8-frame turn")
