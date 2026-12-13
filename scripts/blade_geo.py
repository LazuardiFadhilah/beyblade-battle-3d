"""Shared clean bmesh geometry helpers for 1:1 anime Beyblade parts (1 unit = 1 cm)."""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector


def create_empty_scene_for_part():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def finish_mesh_object(name, bm, col, materials, smooth=True, auto_uv=True):
    """Finalize bmesh -> clean manifold Object with UVs, weighted smooth normals, and collection."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # Eliminate N-gons (>4 sides) cleanly so curved bevels & caps never pinch
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")

    # Box-project clean 0..1 UVs directly in bmesh (zero operator/3D-View dependency)
    if auto_uv:
        uv_lay = bm.loops.layers.uv.verify()
        if bm.verts:
            xs = [v.co.x for v in bm.verts]
            ys = [v.co.y for v in bm.verts]
            zs = [v.co.z for v in bm.verts]
            x0, span_x = min(xs), max(max(xs) - min(xs), 1e-4)
            y0, span_y = min(ys), max(max(ys) - min(ys), 1e-4)
            z0, span_z = min(zs), max(max(zs) - min(zs), 1e-4)
            for f in bm.faces:
                f.normal_update()
                ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
                for l in f.loops:
                    co = l.vert.co
                    if az >= ax and az >= ay:
                        u, v = (co.x - x0) / span_x, (co.y - y0) / span_y
                    elif ax >= ay and ax >= az:
                        u, v = (co.y - y0) / span_y, (co.z - z0) / span_z
                    else:
                        u, v = (co.x - x0) / span_x, (co.z - z0) / span_z
                    l[uv_lay].uv = (u, v)

    # Mark sharp edges > 38 deg via bmesh edge smoothness before converting
    if smooth:
        thresh = math.radians(38.0)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                e.smooth = (ang <= thresh)
            else:
                e.smooth = False

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)

    for m in materials:
        ob.data.materials.append(m)

    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True

    return ob


def add_lathe_solid(bm, profile_rz, segs=32, mat_idx=0, cap_bottom=True, cap_top=True):
    """Revolve a [(r, z), ...] profile around Z into a closed watertight solid.

    profile_rz should go from bottom -> top. If r[0] == 0 or r[-1] == 0, uses pole verts cleanly.
    """
    rings = []
    for r, z in profile_rz:
        if r < 1e-5:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring = [bm.verts.new((r * math.cos(2 * math.pi * i / segs),
                                 r * math.sin(2 * math.pi * i / segs), z))
                    for i in range(segs)]
            rings.append(ring)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1 and len(r1) == segs:
            c = r0[0]
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((c, r1[j], r1[i]))
                f.material_index = mat_idx
        elif len(r0) == segs and len(r1) == 1:
            c = r1[0]
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((r0[i], r0[j], c))
                f.material_index = mat_idx
        elif len(r0) == segs and len(r1) == segs:
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                f.material_index = mat_idx

    if cap_bottom and len(rings[0]) == segs:
        c = bm.verts.new((0.0, 0.0, profile_rz[0][1]))
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((c, rings[0][j], rings[0][i]))
            f.material_index = mat_idx
    if cap_top and len(rings[-1]) == segs:
        c = bm.verts.new((0.0, 0.0, profile_rz[-1][1]))
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((rings[-1][i], rings[-1][j], c))
            f.material_index = mat_idx
    return rings


def add_annular_lathe(bm, outer_rz, inner_rz, segs=32, mat_idx=0, angle_offset=0.0):
    """Build a closed annular ring (with central hole) from outer profile (bot->top) and inner profile (top->bot).

    Returns the cross-section loop ring list.
    """
    section = list(outer_rz) + list(inner_rz)
    m = len(section)
    grid = []
    for i in range(segs):
        a = angle_offset + 2 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        col = [bm.verts.new((r * ca, r * sa, z)) for (r, z) in section]
        grid.append(col)

    for i in range(segs):
        j = (i + 1) % segs
        for k in range(m):
            kn = (k + 1) % m
            f = bm.faces.new((grid[i][k], grid[j][k], grid[j][kn], grid[i][kn]))
            f.material_index = mat_idx
    return grid


def add_extruded_ribbon_2d(bm, outer_pts, inner_pts, z_bot, z_top, bevel=0.04,
                           mat_body=0, mat_top=None):
    """Build a closed beveled 3D loop/wing from paired 2D outer & inner polylines (same length N).

    outer_pts[i] and inner_pts[i] must form a non-self-intersecting quad strip.
    If closed=True (loop), connects N-1 -> 0; here open strips are capped at ends cleanly!
    """
    n = len(outer_pts)
    assert len(inner_pts) == n and n >= 3
    if mat_top is None:
        mat_top = mat_body

    def inset_pt(p_out, p_in, d):
        v = Vector((p_in[0] - p_out[0], p_in[1] - p_out[1]))
        L = v.length
        if L < 1e-6:
            return p_out
        u = v / L
        step = min(d, L * 0.25)
        return (p_out[0] + u.x * step, p_out[1] + u.y * step)

    # 6 profile vertices around cross-section:
    # 0: outer_bot_in, 1: outer_mid_bot, 2: outer_mid_top, 3: outer_top_in,
    # 4: inner_top_in, 5: inner_mid_top, 6: inner_mid_bot, 7: inner_bot_in
    # Simpler 6-pt chamfered cross-section:
    # 0: out_bot, 1: out_top_bevel, 2: out_top_flat, 3: in_top_flat, 4: in_top_bevel, 5: in_bot
    rings = []
    for i in range(n):
        po = outer_pts[i]
        pi = inner_pts[i]
        po_in = inset_pt(po, pi, bevel)
        pi_in = inset_pt(pi, po, bevel)
        ring_coords = [
            (po[0], po[1], z_bot),
            (po[0], po[1], z_top - bevel),
            (po_in[0], po_in[1], z_top),
            (pi_in[0], pi_in[1], z_top),
            (pi[0], pi[1], z_top - bevel),
            (pi[0], pi[1], z_bot),
        ]
        rings.append([bm.verts.new(c) for c in ring_coords])

    m = 6
    for i in range(n - 1):
        for k in range(m):
            kn = (k + 1) % m
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]))
            f.material_index = mat_top if k == 2 else mat_body

    # End caps (quad/tri fan of 6-gon at i=0 and i=n-1)
    f0 = bm.faces.new(rings[0][::-1])
    f0.material_index = mat_body
    f1 = bm.faces.new(rings[-1])
    f1.material_index = mat_body
    return rings


def add_prism_from_2d(bm, pts_2d, z_bot, z_top, bevel=0.04, mat_body=0, mat_top=None):
    """Extrude a closed 2D polygon CCW into a chamfered manifold solid prism."""
    n = len(pts_2d)
    if mat_top is None:
        mat_top = mat_body
    cx = sum(p[0] for p in pts_2d) / n
    cy = sum(p[1] for p in pts_2d) / n

    def shrink(p, d):
        dx, dy = cx - p[0], cy - p[1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            return p
        s = min(d / L, 0.35)
        return (p[0] + dx * s, p[1] + dy * s)

    bot_v = [bm.verts.new((p[0], p[1], z_bot)) for p in pts_2d]
    mid_v = [bm.verts.new((p[0], p[1], z_top - bevel)) for p in pts_2d]
    top_v = [bm.verts.new((*shrink(p, bevel), z_top)) for p in pts_2d]

    for i in range(n):
        j = (i + 1) % n
        f1 = bm.faces.new((bot_v[i], bot_v[j], mid_v[j], mid_v[i]))
        f1.material_index = mat_body
        f2 = bm.faces.new((mid_v[i], mid_v[j], top_v[j], top_v[i]))
        f2.material_index = mat_body

    ft = bm.faces.new(top_v)
    ft.material_index = mat_top
    fb = bm.faces.new(bot_v[::-1])
    fb.material_index = mat_body
    return top_v


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, mat_idx=0):
    """Add an oriented box centered at (cx, cy, cz) with full dimensions (sx, sy, sz)."""
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
    return res["verts"]
