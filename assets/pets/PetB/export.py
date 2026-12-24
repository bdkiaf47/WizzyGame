# Turns the Shadow Trickster from build.py into files for Roblox: PetB.glb and its texture PetB_Color.png.
# It joins the small parts into the 12 pieces that move, and prints where each piece and joint sits, for the game's Pets script.
# Run: blender -b --factory-startup -P export.py
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE, CELL = 1024, 16  # texture width, and the width of the little square each color or color blend gets
PIECES = {  # piece: the object whose origin is its joint, the other objects joined to it, and the piece it hangs from
    "Body": ("Shade_Torso", ["Shade_Neck", "Shade_Mark_Chest", "Shade_Collar", "Shade_Pendant", "Shade_Gem", "Shade_SpineTuft", "Shade_RumpTuft"], "Root"),
    "Head": ("Shade_Head", ["Shade_" + n for n in ("Eyes", "NoseMouth", "Ear_L", "Ear_R", "EarLining_L", "EarLining_R", "Mark_Brow", "Crest")], "Body"),
    "Tail": ("Shade_Tail_A", ["Shade_" + n for n in ("Tail_B", "Tail_C", "TailFlames_A", "TailFlames_B", "TailFlames_C")], "Body"),
    "Crystals": ("Shade_Crystal_1", [f"Shade_Crystal_{n}" for n in range(2, 9)], "Body"),
}
for leg, high, low in (("Front", "Crescent", "Foreleg"), ("Hind", "Thigh", "Hindleg")):
    for side in "LR":
        PIECES["Upper" + leg + side] = (f"Shade_UpperLeg_{leg}{side}", [f"Shade_Mark_{high}{side}"], "Body")
        PIECES["Lower" + leg + side] = (f"Shade_LowerLeg_{leg}{side}", [f"Shade_Paw_{leg}{side}", f"Shade_Mark_{low}{side}"], "Upper" + leg + side)

bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
pet = {"__name__": "pet"}
exec(compile(open(os.path.join(HERE, "build.py"), encoding="utf-8").read(), "build.py", "exec"), pet)
pet["main"]()
bpy.context.view_layer.update()


def srgb(v):
    v = min(max(v, 0), 1)
    return v * 12.92 if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055


# Cut everything into triangles and note the color at each corner
pieces, cells, used = {}, {}, set()
for name, (main, others, parent) in PIECES.items():
    joint = Vector((0, 0, 1.08)) if name == "Crystals" else bpy.data.objects[main].matrix_world.translation.copy()
    points, faces, keys = [], [], []
    for source in [main] + others:
        used.add(source)
        o = bpy.data.objects[source]
        o.data.calc_loop_triangles()
        color, start = o.data.color_attributes["Color"].data, len(points)
        points += [o.matrix_world @ v.co - joint for v in o.data.vertices]
        for t in o.data.loop_triangles:
            faces.append([start + v for v in t.vertices])
            key = tuple(tuple(round(srgb(v), 3) for v in color[i].color[:3]) for i in t.loops)
            keys.append(key)
            cells[key] = None
    pieces[name] = (joint, points, faces, keys, parent)
missed = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Shade_") and o.name not in used and o.name != "Shade_Floor"]
assert not missed, missed

# The texture: one little square for each color or blend, with similar colors side by side so they do not bleed from far away
across = SIZE // CELL
assert len(cells) <= across * across, len(cells)
pixels = [0.0, 0.0, 0.0, 1.0] * (SIZE * SIZE)
linear = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
for n, key in enumerate(sorted(cells, key=lambda k: (round(sum(sum(c) for c in k) / 9, 1), sum(c[0] for c in k), k))):
    left, bottom = n % across * CELL, n // across * CELL
    cells[key] = (left, bottom)
    corners = [[linear(v) for v in c] for c in key]
    for y in range(CELL):
        for x in range(CELL):
            b, c = max((x - 1.5) / 12, 0), max((y - 1.5) / 12, 0)
            total = max(b + c, 1)
            b, c = b / total, c / total
            at = ((bottom + y) * SIZE + left + x) * 4
            pixels[at:at + 3] = [srgb(p * (1 - b - c) + q * b + r * c) for p, q, r in zip(*corners)]
image = bpy.data.images.new("PetB_Color", SIZE, SIZE)
image.pixels = pixels
image.filepath_raw, image.file_format = os.path.join(HERE, "PetB_Color.png"), "PNG"
image.save()

material = bpy.data.materials.new("PetB")
material.use_nodes = True
picture = material.node_tree.nodes.new("ShaderNodeTexImage")
picture.image = image
shader = material.node_tree.nodes["Principled BSDF"]
shader.inputs["Roughness"].default_value = .7
material.node_tree.links.new(picture.outputs[0], shader.inputs["Base Color"])

place = lambda v: "Vector3.new({}, {}, {})".format(*(round(n, 4) + 0.0 for n in (-v[0], v[2], v[1])))  # in the game, pets face -Z
bpy.ops.object.select_all(action="DESELECT")
total = 0
for name, (joint, points, faces, keys, parent) in pieces.items():
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    spots = []
    for key in keys:
        left, bottom = cells[key]
        spots += [v / SIZE for x, y in ((2, 2), (14, 2), (2, 14)) for v in (left + x, bottom + y)]
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", spots)
    mesh.materials.append(material)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.location = joint
    o.select_set(True)
    low, high = (Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max))
    total += len(faces)
    print(f'PIECE {name} = {{ "", {place(joint + (low + high) / 2)}, {place(joint)}, "{parent}" }}, -- {len(faces)} triangles')
print("TOTAL", len(pieces), "pieces,", total, "triangles,", len(cells), "colors")
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "PetB.glb"), use_selection=True, export_format="GLB", export_animations=False)
