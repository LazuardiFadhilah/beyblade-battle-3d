"""G1 Look-Dev Test: verify Blender 5.3 Eevee toon shader + global outline on Apple M1."""
import math
import os
import sys
import bmesh
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import toon_style as ts  # noqa: E402


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_proto_blade(name, loc, primary_mat, accent_mat, metal_mat, wings=4):
    col = bpy.data.collections.get("G1_LookDev")
    if col is None:
        col = bpy.data.collections.new("G1_LookDev")
        bpy.context.scene.collection.children.link(col)

    # Outer attack ring proxy with beveled teeth
    bm = bmesh.new()
    segs = 32
    r_in, r_out = 1.4, 2.4
    top_z, bot_z = 2.0, 1.5
    for i in range(segs):
        a0 = 2 * math.pi * i / segs
        phase = (wings * i / segs) % 1.0
        r = r_out if phase < 0.45 else 1.85
        bm.verts.new((r * math.cos(a0), r * math.sin(a0), bot_z))
        bm.verts.new((r * math.cos(a0), r * math.sin(a0), top_z))
    bm.verts.ensure_lookup_table()
    for i in range(segs):
        j = (i + 1) % segs
        v0, v1 = bm.verts[2 * i], bm.verts[2 * i + 1]
        v2, v3 = bm.verts[2 * j + 1], bm.verts[2 * j]
        bm.faces.new((v0, v3, v2, v1))
    top_vs = [bm.verts[2 * i + 1] for i in range(segs)]
    bot_vs = [bm.verts[2 * i] for i in range(segs)][::-1]
    bm.faces.new(top_vs)
    bm.faces.new(bot_vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    me = bpy.data.meshes.new(name + "_ring")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name + "_ring", me)
    ob.location = loc
    col.objects.link(ob)
    ob.data.materials.append(primary_mat)
    bev = ob.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.06
    bev.segments = 2
    bev.limit_method = "ANGLE"
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    ts.apply_global_outline(ob, 1.0)

    # Metal weight disk cylinder
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=2.15, depth=0.4, location=(loc[0], loc[1], 1.25))
    wd = bpy.context.active_object
    wd.name = name + "_wd"
    wd.data.materials.append(metal_mat)
    ts.apply_global_outline(wd, 1.0)

    # Bit chip plate
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.82, depth=0.35, location=(loc[0], loc[1], 2.2))
    bc = bpy.context.active_object
    bc.name = name + "_bitchip"
    bc.data.materials.append(accent_mat)
    ts.apply_global_outline(bc, 1.0)

    # Blade base
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.35, radius2=1.3, depth=1.0, location=(loc[0], loc[1], 0.5))
    bb = bpy.context.active_object
    bb.name = name + "_base"
    bb.data.materials.append(accent_mat)
    ts.apply_global_outline(bb, 1.0)


def run():
    clear_scene()
    sc = ts.setup_scene_defaults(samples=32, res_x=1280, res_y=720)
    ts.rig_lighting_standard(sc)

    # Mini arena dish floor
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=14.0, depth=0.6, location=(0, 0, -0.3))
    floor = bpy.context.active_object
    floor.name = "test_arena_dish"
    floor.data.materials.append(ts.get_or_create_toon_material("mat_toon_arena_dish"))

    m_blue = ts.get_or_create_toon_material("mat_toon_blue")
    m_cyan = ts.get_or_create_toon_material("mat_toon_cyan")
    m_silver_c = ts.get_or_create_toon_material("mat_toon_silver_cool")

    m_red = ts.get_or_create_toon_material("mat_toon_red")
    m_gold = ts.get_or_create_toon_material("mat_toon_gold")
    m_silver_w = ts.get_or_create_toon_material("mat_toon_silver_warm")

    make_proto_blade("proto_dragoon", (-3.2, 0.0, 0.0), m_blue, m_cyan, m_silver_c, wings=4)
    make_proto_blade("proto_dranzer", (3.2, 0.0, 0.0), m_red, m_gold, m_silver_w, wings=2)

    # Camera 3/4 low angle
    cam_d = bpy.data.cameras.new("LookDev_Cam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("LookDev_Cam", cam_d)
    sc.collection.objects.link(cam)
    cam.location = (0.0, -13.5, 5.2)
    from mathutils import Vector
    direction = Vector((0.0, 0.0, 1.2)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    out_path = os.path.join(ROOT, "00_styleguide", "ref", "toon_lookdev_test.png")
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"@@JSON@@ {{\"ok\": true, \"out\": \"{out_path}\"}}")


if __name__ == "__main__":
    run()
