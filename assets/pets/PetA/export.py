# Turns the Emberfox from build.py into files for Roblox: PetA.glb and its texture PetA_Color.png.
# It joins the small parts into the 11 pieces that move, and prints where each piece and joint sits, for the game's Pets script.
# Run: blender -b --factory-startup -P export.py [-- folder for a check picture]
import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE, STEPS = 512, 16  # texture width, and how many brightness steps each plain color gets
LEGS = ("FrontL", "FrontR", "HindL", "HindR")
PIECES = {  # piece: the object whose origin is its joint, the other objects joined to it, and the piece it hangs from
    "Body": ("Ember_Torso", ["Ember_Neck", "Ember_Mane_Crest", "Ember_Mane_Chest", "Ember_Mane_SideL", "Ember_Mane_SideR"], None),
    "Head": ("Ember_Head", ["Ember_Eyes", "Ember_Face", "Ember_Ear_L", "Ember_Ear_R"], "Body"),
    "Tail": ("Ember_TailRoot", ["Ember_Tail_" + n for n in ("Heart", "Front", "Main", "Upper", "Back", "Lower", "Under")], "Body"),
}
for leg in LEGS:
    PIECES["Upper" + leg] = ("Ember_UpperLeg_" + leg, [], "Body")
    PIECES["Lower" + leg] = ("Ember_LowerLeg_" + leg, ["Ember_Cuff_" + leg, "Ember_Paw_" + leg], "Upper" + leg)

bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
pet = {"__name__": "pet"}
exec(compile(open(os.path.join(HERE, "build.py"), encoding="utf-8").read(), "build.py", "exec"), pet)
pet["main"]()
bpy.context.view_layer.update()
heat = pet["heat"]
PLAIN = [pet[n] for n in ("CHARCOAL", "PAW", "GROOVE", "CREAM", "MARK", "INK", "GOLD", "IRIS", "PUPIL", "NOSE", "MOUTH", "LINING")]
FLAMES = [heat(i / 400) for i in range(401)]


def srgb(v):
    v = min(max(v, 0), 1)
    return v * 12.92 if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055


def fit(color, base):
    """How much brighter than base the color is, and how far off it is after allowing for that."""
    k = sum(a * b for a, b in zip(color, base)) / sum(b * b for b in base)
    return k, sum((a - b * k) ** 2 for a, b in zip(color, base))


def plain_spot(color):
    row = min(range(len(PLAIN)), key=lambda i: fit(color, PLAIN[i])[1] + (fit(color, PLAIN[i])[0] - 1) ** 2 * .01)
    k = fit(color, PLAIN[row])[0]
    column = min(max(round((k - .88) / .24 * (STEPS - 1)), 0), STEPS - 1)
    return (column + .5) / STEPS, (row + .5) / STEPS / 2


def flame_spot(color):
    t = min(range(401), key=lambda i: fit(color, FLAMES[i])[1])
    k = fit(color, FLAMES[t])[0]
    return (t / 400 * (SIZE - 2) + 1) / SIZE, .5 + min(max((k - .88) / .24, .02), .98) / 2


# The texture: plain colors in the bottom half, the flame blend from red to gold in the top half
image = bpy.data.images.new("PetA_Color", SIZE, SIZE)
pixels = []
for y in range(SIZE):
    for x in range(SIZE):
        if y < SIZE // 2:
            base, k = PLAIN[min(y * STEPS * 2 // SIZE, len(PLAIN) - 1)], .88 + .24 * (x * STEPS // SIZE) / (STEPS - 1)
        else:
            base, k = heat((x - .5) / (SIZE - 2)), .88 + .24 * (y - SIZE / 2) / (SIZE / 2)
        pixels += [srgb(v * k) for v in base] + [1]
image.pixels = pixels
image.filepath_raw, image.file_format = os.path.join(HERE, "PetA_Color.png"), "PNG"
image.save()

material = bpy.data.materials.new("PetA")
material.use_nodes = True
picture = material.node_tree.nodes.new("ShaderNodeTexImage")
picture.image = image
shader = material.node_tree.nodes["Principled BSDF"]
shader.inputs["Roughness"].default_value = .7
material.node_tree.links.new(picture.outputs[0], shader.inputs["Base Color"])

made, layout, used = {}, {}, set()
for name, (main, others, parent) in PIECES.items():
    joint = bpy.data.objects[main].matrix_world.translation.copy()
    points, faces, spots = [], [], []
    for source in [main] + others:
        used.add(source)
        o = bpy.data.objects[source]
        find = flame_spot if o.data.materials[0].name == "Ember_Flame" else plain_spot
        color, start = o.data.color_attributes["Color"].data, len(points)
        points += [o.matrix_world @ v.co - joint for v in o.data.vertices]
        for p in o.data.polygons:
            faces.append([start + v for v in p.vertices])
            spots += [find(tuple(color[i].color)[:3]) for i in p.loop_indices]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", [v for s in spots for v in s])
    mesh.materials.append(material)
    o = made[name] = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.location = joint
    low, high = ([f(p[i] for p in points) for i in range(3)] for f in (min, max))
    middle = joint + (Vector(low) + Vector(high)) / 2
    turn = lambda v: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]  # Blender's axes to Roblox's
    layout[name] = {"middle": turn(middle), "joint": turn(joint), "parent": parent, "triangles": sum(len(p.vertices) - 2 for p in mesh.polygons),
                    "size": [round(high[0] - low[0], 4), round(high[2] - low[2], 4), round(high[1] - low[1], 4)]}
missed = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Ember_") and o.name not in used and o.name != "Ember_Floor"]
assert not missed, missed
print("LAYOUT", json.dumps(layout))
print("TRIANGLES", sum(p["triangles"] for p in layout.values()))
bpy.ops.object.select_all(action="DESELECT")
for o in made.values():
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "PetA.glb"), use_selection=True, export_format="GLB", export_animations=False)

if "--" in sys.argv:  # a picture with the texture on, to compare with the original
    for name in used:
        bpy.data.objects[name].hide_render = True
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1100, 900
    bpy.context.scene.render.filepath = os.path.join(sys.argv[sys.argv.index("--") + 1], "peta_textured.png")
    bpy.ops.render.render(write_still=True)
