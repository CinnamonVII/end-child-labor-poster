"""
epic_environment.py — Zone 2 Monumental Cliff Promontory & Zone 1 Industrial Abyss,
Collapsed Factory Ruins, Procedural Twisted Steel I-Beams/Rebar, and Foreground
Jagged Impaling Metal Spike.
"""
import math
import random
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from epic_config import (
    ABYSS_FLOOR_Z,
    CLIFF_LIP,
    FG_SPIKE_BASE,
    FG_SPIKE_TIP,
    asset_path,
    link_obj,
    set_smooth,
)
from epic_materials import darken_imported_cliff_materials


def _import_gltf_group(rel_path: str, group_name: str, col, loc, scale, rot_deg):
    """Import a glTF/GLB bundle, parent all imported roots under a clean transform Empty."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=asset_path(rel_path))
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]

    empty = bpy.data.objects.new(group_name, None)
    empty.location = loc
    empty.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    empty.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_obj(empty, col)

    for r in roots:
        r.parent = empty
    for o in added:
        link_obj(o, col)
    bpy.context.view_layer.update()
    return empty, added


# ==============================================================================
# ZONE 2 — MONUMENTAL CLIFF PROMONTORY (LEFT-TO-CENTER)
# ==============================================================================

def build_cliff_promontory(col_cliff, mats):
    """
    Imports 8K Poly Haven glTF cliff & rock scans (all naturally facing -Y toward camera!),
    positions them so 100% of every camera-facing square meter is raw, jagged, soot-blackened
    photogrammetry rock jutting from the left edge to CLIFF_LIP (-0.72, 0, 5.05),
    darkens them into coal-shale, and scatters scree boulders + falling pebbles.
    """
    all_cliff_meshes = []
    rng = random.Random(1912)

    # 1. Hero Overhanging Precipice: coastal_cliff_01_8k.gltf (native ~92 x 11 x 10.3m, facing -Y!)
    # Placed so its jagged front overhang juts cleanly right to X ~ -0.75 at Z ~ 5.0!
    _, added = _import_gltf_group(
        "polyhaven/coastal_cliff_01/coastal_cliff_01_8k.gltf",
        "Cliff_HeroOverhang",
        col_cliff,
        loc=(-7.35, -0.25, -0.15),
        scale=(0.158, 0.42, 0.54),
        rot_deg=(2.0, 4.0, -6.0),
    )
    all_cliff_meshes.extend(added)

    # 2. Secondary Anchor Mass (left-front & rear cliff strata): coastal_cliff_02_8k.gltf (native ~41 x 8.6 x 10m, facing -Y!)
    _, added = _import_gltf_group(
        "polyhaven/coastal_cliff_02/coastal_cliff_02_8k.gltf",
        "Cliff_FrontLeftStrata",
        col_cliff,
        loc=(-5.65, -0.55, -0.35),
        scale=(0.24, 0.46, 0.56),
        rot_deg=(3.0, 2.0, 6.0),
    )
    all_cliff_meshes.extend(added)

    _, added = _import_gltf_group(
        "polyhaven/coastal_cliff_02/coastal_cliff_02_8k.gltf",
        "Cliff_RearAnchor",
        col_cliff,
        loc=(-6.4, 3.2, -0.25),
        scale=(0.26, 0.52, 0.65),
        rot_deg=(0.0, 3.0, 14.0),
    )
    all_cliff_meshes.extend(added)

    # 3. Recessed Rugged Dark Shale Footing Shelf (tucked strictly BEHIND front rim photogrammetry rocks so ZERO smooth edge ever shows!)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=32, y_segments=20, size=1.0)
    for v in bm.verts:
        u = (v.co.x + 1.0) * 0.5
        w = (v.co.y + 1.0) * 0.5
        x = -7.8 + u * 6.55
        y = -0.35 + w * 3.60
        z = 4.96 + 0.14 * math.sin(x * 1.4 + y * 1.1) + rng.uniform(-0.08, 0.08)
        v.co = Vector((x, y, z))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.65)
    mesh = bpy.data.meshes.new("Cliff_HiddenFootingMesh")
    bm.to_mesh(mesh)
    bm.free()
    plateau = bpy.data.objects.new("Cliff_HiddenFooting", mesh)
    plateau.data.materials.append(mats["soot_cliff_main"])
    set_smooth(plateau, True)
    link_obj(plateau, col_cliff)

    # 4. Sheer Climbable & Front Photogrammetry Rock Faces cladding 100% of the visible front cliff wall & overhang!
    # rock_face_01 dims=[4.95, 3.83, 3.56] (facing -Y/+Z), rock_face_02 dims=[2.71, 2.13, 2.47] (facing -Y/+Z)
    rf_placements = [
        # Right sheer climbable precipice directly below the jumper's lip
        ("polyhaven/rock_face_01/rock_face_01_8k.gltf", "Cliff_ClimbWall_Upper", (-2.25, -0.55, 1.80), (0.92, 0.92, 1.05), (12.0, 10.0, -68.0)),
        ("polyhaven/rock_face_02/rock_face_02_8k.gltf", "Cliff_ClimbWall_Mid", (-1.95, -0.75, -0.15), (1.35, 1.20, 1.35), (8.0, 6.0, -76.0)),
        ("polyhaven/rock_face_01/rock_face_01_8k.gltf", "Cliff_ClimbWall_Lower", (-2.65, -1.05, -2.20), (1.15, 1.15, 1.20), (4.0, 6.0, -62.0)),
        # Jagged camera-facing front wall across left & center cliff (ZERO smooth surfaces!)
        ("polyhaven/rock_face_01/rock_face_01_8k.gltf", "Cliff_FrontWall_Center", (-3.55, -1.65, 1.95), (1.15, 0.95, 1.15), (18.0, 4.0, -14.0)),
        ("polyhaven/rock_face_01/rock_face_01_8k.gltf", "Cliff_FrontWall_LeftUpper", (-6.15, -1.45, 1.75), (1.22, 1.00, 1.18), (16.0, -6.0, 12.0)),
        ("polyhaven/rock_face_02/rock_face_02_8k.gltf", "Cliff_FrontWall_LeftLow", (-4.85, -1.95, -0.55), (1.55, 1.25, 1.45), (14.0, 8.0, -8.0)),
        ("polyhaven/rock_face_02/rock_face_02_8k.gltf", "Cliff_FrontLip_Jagged", (-1.55, -1.50, 2.45), (0.92, 0.85, 1.05), (12.0, 14.0, -42.0)),
    ]
    for rel, nm, loc, sc, rot in rf_placements:
        _, added = _import_gltf_group(rel, nm, col_cliff, loc, sc, rot)
        all_cliff_meshes.extend(added)

    # 5. Jagged Scree, Rim Boulders & Falling Rock Margin (boulder_01 + rock_09)
    boulder_spots = [
        ((-1.28, -0.82, 4.88), (0.55, 0.48, 0.44), (10, -14, 35)),
        ((-2.35, -1.35, 4.92), (0.78, 0.62, 0.56), (-8, 12, 110)),
        ((-3.95, -1.35, 5.00), (0.95, 0.76, 0.68), (4, -6, 62)),
        ((-5.55, -1.20, 5.04), (1.05, 0.82, 0.72), (-12, 10, -42)),
        ((-1.05, 0.55, 4.92), (0.42, 0.38, 0.36), (18, 22, -25)),
        # Mid-fall boulders tumbling off the precipice lip
        ((-0.45, -0.55, 3.65), (0.24, 0.22, 0.20), (42, 65, 18)),
        ((-0.28, -0.78, 2.15), (0.19, 0.16, 0.18), (-35, 80, 95)),
        # Abyss scree boulders at foot of cliff
        ((-1.30, -1.80, -1.55), (1.05, 0.90, 0.80), (6, -12, 40)),
        ((-2.85, -3.10, -1.50), (1.25, 1.10, 0.95), (-10, 8, 145)),
    ]
    for i, (loc, sc, rot) in enumerate(boulder_spots):
        _, added = _import_gltf_group(
            "polyhaven/boulder_01/boulder_01_8k.gltf",
            f"Cliff_Boulder_{i:02d}",
            col_cliff,
            loc,
            sc,
            rot,
        )
        all_cliff_meshes.extend(added)

    # Darken all imported Poly Haven cliff & boulder scans into soot-blackened industrial shale!
    darken_imported_cliff_materials(all_cliff_meshes, soot_strength=0.15, extra_rock="Rock035")

    # 6. Cascade of falling loose gravel/dust pebbles trickling off cliff lip beneath jumper's takeoff
    # Import rock_09 once and instance 42 falling pebbles & scree chunks!
    _, r9_added = _import_gltf_group(
        "polyhaven/rock_09/rock_09_8k.gltf",
        "Cliff_Pebble_Template",
        col_cliff,
        loc=(-0.78, -0.35, 4.88),
        scale=(1.4, 1.4, 1.4),
        rot_deg=(12, 24, 30),
    )
    darken_imported_cliff_materials(r9_added, soot_strength=0.14, extra_rock="Gravel022")
    src_mesh = next((o.data for o in r9_added if o.type == "MESH"), None)

    if src_mesh:
        for i in range(44):
            t = i / 44.0
            px = CLIFF_LIP.x - 0.18 + rng.uniform(-0.32, 0.45) + 0.35 * (t ** 1.3)
            py = CLIFF_LIP.y - 0.25 + rng.uniform(-0.55, 0.45)
            pz = CLIFF_LIP.z - 0.12 - t * 4.4 + rng.uniform(-0.18, 0.12)
            pobj = bpy.data.objects.new(f"Cliff_FallingPebble_{i:02d}", src_mesh)
            s = rng.uniform(0.55, 2.35)
            pobj.location = (px, py, pz)
            pobj.scale = (s, s * rng.uniform(0.8, 1.3), s * rng.uniform(0.7, 1.2))
            pobj.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
            link_obj(pobj, col_cliff)


# ==============================================================================
# ZONE 1 — INDUSTRIAL ABYSS, COLLAPSED RUINS, I-BEAMS & FOREGROUND SPIKE
# ==============================================================================

def _create_twisted_i_beam(name, length, width, height, flange_t, web_t, bend_deg, twist_deg, mat, col):
    """Build a genuine beveled structural steel I-beam (true I-profile) bent & twisted."""
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    ht = web_t * 0.5
    # 12-vertex true I-section cross profile in YZ plane, extruded along X
    profile_yz = [
        (-hw, -hh), (hw, -hh), (hw, -hh + flange_t),
        (ht, -hh + flange_t), (ht, hh - flange_t),
        (hw, hh - flange_t), (hw, hh), (-hw, hh),
        (-hw, hh - flange_t), (-ht, hh - flange_t),
        (-ht, -hh + flange_t), (-hw, -hh + flange_t),
    ]
    segs = 22
    rings = []
    for s in range(segs + 1):
        u = s / segs
        x = (u - 0.5) * length
        # Apply smooth bend + twist directly in vertex coordinates for rock-solid normals
        ang_twist = math.radians(twist_deg) * (u - 0.5)
        bend_r = math.radians(bend_deg) * ((u - 0.5) ** 2) * 2.2
        ct, st = math.cos(ang_twist), math.sin(ang_twist)
        ring = []
        for py, pz in profile_yz:
            ry = py * ct - pz * st
            rz = py * st + pz * ct + bend_r
            ring.append(bm.verts.new((x, ry, rz)))
        rings.append(ring)

    n = len(profile_yz)
    for s in range(segs):
        r0, r1 = rings[s], rings[s + 1]
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    # Cap both ends
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.008
    bev.segments = 2
    bev.limit_method = "ANGLE"
    set_smooth(obj, False)
    link_obj(obj, col)
    return obj


def _create_bent_rebar_cluster(name, count, loc, mat, col, seed=1):
    rng = random.Random(seed)
    bm = bmesh.new()
    for i in range(count):
        base = Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 0.0))
        d = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0.7, 1.4))).normalized()
        pts = [base]
        cur = base.copy()
        for k in range(5):
            cur = cur + d * rng.uniform(0.22, 0.42)
            d = (d + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(-0.2, 0.15)))).normalized()
            pts.append(cur.copy())
        rad = rng.uniform(0.012, 0.022)
        sides = 6
        prev_ring = None
        for idx, pt in enumerate(pts):
            tang = (pts[min(idx + 1, len(pts) - 1)] - pts[max(idx - 1, 0)]).normalized()
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
            u_ax = tang.cross(ref).normalized()
            v_ax = tang.cross(u_ax).normalized()
            ring = []
            for s in range(sides):
                a = (2.0 * math.pi * s) / sides
                ring.append(bm.verts.new(pt + (u_ax * math.cos(a) + v_ax * math.sin(a)) * rad))
            if prev_ring:
                for s in range(sides):
                    s2 = (s + 1) % sides
                    bm.faces.new((prev_ring[s], prev_ring[s2], ring[s2], ring[s]))
            prev_ring = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def build_foreground_impaling_spike(col_abyss, mats):
    """
    FOREGROUNDS HERO SHOCK BEAT (Section 2):
    Jagged forged rusted-steel I-beam spear / bent rebar spike jutting sharply upward
    out of dark lower-foreground rubble (anchored left-of-center CLEANLY ABOVE the
    bottom 16% typography scrim!), with Geometry Nodes jagged fracture noise &
    stained rusted steel shader.
    """
    bm = bmesh.new()
    # Tapered broken I-beam spear from FG_SPIKE_BASE -> FG_SPIKE_TIP
    vec = FG_SPIKE_TIP - FG_SPIKE_BASE
    total_len = vec.length
    segs = 28
    # Sleek 9cm industrial rebar/H-pike shaft tapering to a sharp sheared spear point (never obscures chest!)
    base_profile = [
        (-0.048, -0.038), (0.048, -0.038), (0.048, -0.020),
        (0.015, -0.020), (0.015, 0.020),
        (0.048, 0.020), (0.048, 0.038), (-0.048, 0.038),
        (-0.048, 0.020), (-0.015, 0.020),
        (-0.015, -0.020), (-0.048, -0.020),
    ]
    rng = random.Random(777)
    rings = []
    for s in range(segs + 1):
        t = s / segs
        z = t * total_len
        # Sleek uniform steel shaft through chest (t~0.74), then razor-tapered lance tip!
        taper = 1.0 - 0.10 * t
        if t > 0.72:
            u = (t - 0.72) / 0.28
            taper *= max(0.10, (1.0 - u * 0.90))
        twist = math.radians(18.0) * (t ** 1.3)
        bend_x = 0.03 * math.sin(t * math.pi * 0.9)
        ct, st = math.cos(twist), math.sin(twist)
        ring = []
        for px, py in base_profile:
            jag = 1.0 + (rng.uniform(-0.10, 0.14) if t > 0.70 else rng.uniform(-0.02, 0.02))
            x = (px * ct - py * st) * taper * jag + bend_x
            y = (px * st + py * ct) * taper * jag
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    n = len(base_profile)
    for s in range(segs):
        r0, r1 = rings[s], rings[s + 1]
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    tip_v = bm.verts.new((0.004, -0.004, total_len + 0.08))
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((rings[-1][k], rings[-1][k2], tip_v))
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("FG_ImpalingSpike_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    spike = bpy.data.objects.new("FG_ImpalingSpike", mesh)
    spike.location = FG_SPIKE_BASE
    # Align +Z axis along FG_SPIKE_BASE -> FG_SPIKE_TIP
    spike.rotation_mode = "QUATERNION"
    spike.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    spike.data.materials.append(mats["spike_steel"])

    # Keep razor-sharp structural H-beam flanges via SIMPLE subdiv + Bevel + Geometry Nodes jagged fracture!
    bev = spike.modifiers.new("SharpBevel", "BEVEL")
    bev.width = 0.006
    bev.segments = 2
    bev.limit_method = "ANGLE"

    sub = spike.modifiers.new("Subdiv", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = 2
    sub.render_levels = 2

    gn_mod = spike.modifiers.new("JaggedFracture", "NODES")
    gn_tree = bpy.data.node_groups.new("GN_SpikeFracture", "GeometryNodeTree")
    gn_tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    gn_tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gn_mod.node_group = gn_tree

    n_in = gn_tree.nodes.new("NodeGroupInput")
    n_out = gn_tree.nodes.new("NodeGroupOutput")
    set_pos = gn_tree.nodes.new("GeometryNodeSetPosition")
    norm = gn_tree.nodes.new("GeometryNodeInputNormal")
    noise = gn_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 11.5
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.72
    sub_m = gn_tree.nodes.new("ShaderNodeMath")
    sub_m.operation = "SUBTRACT"
    sub_m.inputs[1].default_value = 0.5
    sc_v = gn_tree.nodes.new("ShaderNodeVectorMath")
    sc_v.operation = "SCALE"
    mul_s = gn_tree.nodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    mul_s.inputs[1].default_value = 0.015

    gn_tree.links.new(n_in.outputs["Geometry"], set_pos.inputs["Geometry"])
    gn_tree.links.new(noise.outputs["Fac"], sub_m.inputs[0])
    gn_tree.links.new(sub_m.outputs["Value"], mul_s.inputs[0])
    gn_tree.links.new(norm.outputs["Normal"], sc_v.inputs[0])
    gn_tree.links.new(mul_s.outputs["Value"], sc_v.inputs["Scale"])
    gn_tree.links.new(sc_v.outputs["Vector"], set_pos.inputs["Offset"])
    gn_tree.links.new(set_pos.outputs["Geometry"], n_out.inputs["Geometry"])

    set_smooth(spike, False)
    link_obj(spike, col_abyss)

    # Companion jagged sheared steel girder + rebar spikes framing the main spear in foreground rubble!
    comp_beam = _create_twisted_i_beam(
        "FG_CompanionGirder",
        length=2.1,
        width=0.14,
        height=0.18,
        flange_t=0.020,
        web_t=0.018,
        bend_deg=18,
        twist_deg=26,
        mat=mats["rusted_steel"],
        col=col_abyss,
    )
    comp_beam.location = FG_SPIKE_BASE + Vector((-0.34, 0.22, 0.55))
    comp_beam.rotation_euler = (math.radians(14), math.radians(-72), math.radians(-18))

    _create_bent_rebar_cluster("FG_SpikeBaseRebar", 9, FG_SPIKE_BASE + Vector((0.05, 0.15, -0.10)), mats["rusted_steel"], col_abyss, seed=42)

    # Dark soot rubble shard tucked low beneath the bottom scrim (uses BOX-mapped soot_cliff_main so zero UV grey blob!)
    bm2 = bmesh.new()
    bmesh.ops.create_icosphere(bm2, subdivisions=3, radius=0.82)
    for v in bm2.verts:
        v.co.x *= 1.35
        v.co.y *= 1.05
        v.co.z *= 0.45
        v.co += Vector((rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(-0.12, 0.12)))
    m2 = bpy.data.meshes.new("FG_RubbleMound_Mesh")
    bm2.to_mesh(m2)
    bm2.free()
    mound = bpy.data.objects.new("FG_RubbleMound", m2)
    mound.location = FG_SPIKE_BASE + Vector((-0.15, 0.15, -0.58))
    mound.data.materials.append(mats["soot_cliff_main"])
    set_smooth(mound, False)
    link_obj(mound, col_abyss)

    # Viscous 3D blood streaks & pooled drips running down the steel spike below the impaled chest
    bm_b = bmesh.new()
    spike_dir = vec.normalized()
    for si in range(7):
        ang = rng.uniform(0, 2.0 * math.pi)
        r_off = Vector((math.cos(ang) * 0.048, math.sin(ang) * 0.048, 0.0))
        top_p = FG_SPIKE_BASE + spike_dir * rng.uniform(total_len * 0.68, total_len * 0.88) + r_off
        streak_len = rng.uniform(0.32, 0.78)
        steps = 8
        prev_ring = None
        for k in range(steps):
            u = k / (steps - 1)
            p = top_p - spike_dir * (u * streak_len) + Vector((0.0, 0.0, -0.03 * u))
            rad = 0.015 * (1.0 - 0.55 * u) + (0.010 if k == steps - 1 else 0.0)
            ring = [bm_b.verts.new(p + Vector((math.cos(a) * rad, math.sin(a) * rad, 0.0))) for a in (0.0, 1.57, 3.14, 4.71)]
            if prev_ring:
                for s_i in range(4):
                    s2 = (s_i + 1) % 4
                    bm_b.faces.new((prev_ring[s_i], prev_ring[s2], ring[s2], ring[s_i]))
            prev_ring = ring
        # Tear droplet at bottom of streak
        ret = bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=rng.uniform(0.014, 0.024))
        drop_p = top_p - spike_dir * streak_len - Vector((0.0, 0.0, 0.05))
        for v in ret["verts"]:
            v.co.z *= 1.55
            v.co += drop_p
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bm_blood = bpy.data.meshes.new("FG_SpikeBloodStreaks_Mesh")
    bm_b.to_mesh(bm_blood)
    bm_b.free()
    b_obj = bpy.data.objects.new("FG_SpikeBloodStreaks", bm_blood)
    b_obj.data.materials.append(mats["blood_stain"])
    set_smooth(b_obj, True)
    link_obj(b_obj, col_abyss)

    return spike


def build_abyss_and_ruins(col_abyss, mats):
    """
    Builds the suffocating bottom industrial chasm:
    - Subdivided uneven displaced ash/concrete pit terrain
    - Half-collapsed modular_factory_facade_4k + concrete_road_barrier 1 & 2
    - 16 twisted steel I-beams + bent rebar clusters + scrap piles
    - Foreground jagged impaling steel spike
    """
    rng = random.Random(191201)

    # 1. Deep Uneven Pit Floor Terrain
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=96, y_segments=96, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x = v.co.x * 18.0
        y = v.co.y * 16.0 + 1.5
        # Bowl-like chasm floor dipping in center, rising into rubble banks on edges
        pit_bowl = 0.018 * (x ** 2) + 0.012 * ((y - 1.0) ** 2)
        crater = -0.55 * math.exp(-((x - 0.5) ** 2 + (y - 0.5) ** 2) / 14.0)
        undul = 0.28 * math.sin(x * 0.65) * math.cos(y * 0.55) + 0.14 * math.sin(x * 1.9 - y * 1.4)
        z = ABYSS_FLOOR_Z + pit_bowl + crater + undul + rng.uniform(-0.08, 0.08)
        v.co = Vector((x, y, z))
    for f in bm.faces:
        for loop in f.loops:
            loop[uv_layer].uv = ((loop.vert.co.x + 18.0) / 36.0, (loop.vert.co.y + 14.5) / 32.0)
    mesh = bpy.data.meshes.new("Abyss_PitTerrain_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    terrain = bpy.data.objects.new("Abyss_PitTerrain", mesh)
    terrain.data.materials.append(mats["abyss_floor"])
    sub = terrain.modifiers.new("Subdiv", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    set_smooth(terrain, True)
    link_obj(terrain, col_abyss)

    # 2. Collapsed Factory Facade Ruins (shattered/tilted into rear chasm wall)
    # Native dims ~53 x 5.4 x 29m -> scale 0.22 -> ~11.7m x 1.2m x 6.4m ruined factory hulk
    ruin_meshes = []
    _, f_added = _import_gltf_group(
        "polyhaven/modular_factory_facade/modular_factory_facade_4k.gltf",
        "Abyss_CollapsedFactory_Rear",
        col_abyss,
        loc=(2.8, 10.5, -2.6),
        scale=(0.20, 0.20, 0.20),
        rot_deg=(12.0, -16.0, -18.0),
    )
    ruin_meshes.extend(f_added)

    # Secondary tilted factory fragment partially buried left-rear beneath the cliff
    _, f_added2 = _import_gltf_group(
        "polyhaven/modular_factory_facade/modular_factory_facade_4k.gltf",
        "Abyss_CollapsedFactory_Left",
        col_abyss,
        loc=(-5.2, 8.8, -3.2),
        scale=(0.17, 0.17, 0.17),
        rot_deg=(-14.0, 22.0, 24.0),
    )
    ruin_meshes.extend(f_added2)

    # Darken factory facade materials heavily with soot & blend brick ruin feel
    darken_imported_cliff_materials(ruin_meshes, soot_strength=0.14, extra_rock="Concrete031")

    # 3. Half-buried Concrete Road Barriers as shattered concrete ruin slabs
    barrier_spots = [
        ("polyhaven/concrete_road_barrier/concrete_road_barrier_4k.gltf", (1.6, -2.8, -1.75), (1.35, 1.35, 1.35), (22, -18, 35)),
        ("polyhaven/concrete_road_barrier_02/concrete_road_barrier_02_4k.gltf", (-1.4, -3.6, -1.65), (1.25, 1.25, 1.25), (-18, 28, 115)),
        ("polyhaven/concrete_road_barrier/concrete_road_barrier_4k.gltf", (3.8, 0.8, -1.55), (1.55, 1.55, 1.55), (14, 32, -55)),
        ("polyhaven/concrete_road_barrier_02/concrete_road_barrier_02_4k.gltf", (0.2, 2.6, -1.70), (1.40, 1.40, 1.40), (-26, -15, 72)),
        ("polyhaven/concrete_road_barrier/concrete_road_barrier_4k.gltf", (-3.1, 1.8, -1.55), (1.50, 1.50, 1.50), (30, 18, 160)),
        # Grounded ruin slabs tucked deeper so no bright vertical planks distract on lower right
        ("polyhaven/concrete_road_barrier/concrete_road_barrier_4k.gltf", (0.85, 4.20, -1.22), (1.45, 1.45, 1.25), (18, -22, 34)),
        ("polyhaven/concrete_road_barrier_02/concrete_road_barrier_02_4k.gltf", (2.65, 5.10, -1.15), (1.40, 1.40, 1.25), (-16, 24, -48)),
        ("polyhaven/concrete_road_barrier/concrete_road_barrier_4k.gltf", (-1.15, 4.80, -1.10), (1.45, 1.45, 1.25), (14, 18, 108)),
    ]
    b_meshes = []
    for i, (rel, loc, sc, rot) in enumerate(barrier_spots):
        _, added = _import_gltf_group(rel, f"Abyss_ConcreteSlab_{i:02d}", col_abyss, loc, sc, rot)
        b_meshes.extend(added)
    darken_imported_cliff_materials(b_meshes, soot_strength=0.18, extra_rock="Concrete031")

    # 3B. Raised Ash & Rubble Heap Mound in lower-center/right chasm supporting the Mountain of Dead Children (v=0.20..0.31)
    bm_heap = bmesh.new()
    bmesh.ops.create_grid(bm_heap, x_segments=32, y_segments=24, size=1.0)
    for v in bm_heap.verts:
        u = v.co.x  # -1..1
        w = v.co.y  # -1..1
        x = 1.65 + u * 2.55
        y = 5.10 + w * 2.15
        dome = math.exp(-(u * u * 1.3 + w * w * 1.5)) * 2.55
        jag = 0.16 * math.sin(x * 3.1 + y * 2.7) + rng.uniform(-0.07, 0.07)
        z = -1.25 + dome + jag
        v.co = Vector((x, y, z))
    bmesh.ops.recalc_face_normals(bm_heap, faces=bm_heap.faces)
    heap_mesh = bpy.data.meshes.new("Abyss_BodyHeapMound_Mesh")
    bm_heap.to_mesh(heap_mesh)
    bm_heap.free()
    heap_obj = bpy.data.objects.new("Abyss_BodyHeapMound", heap_mesh)
    heap_obj.data.materials.append(mats["soot_cliff_main"])
    set_smooth(heap_obj, True)
    link_obj(heap_obj, col_abyss)

    # 4. 16 Procedural Twisted Steel I-Beams jutting from abyss wreckage
    beam_specs = [
        ((1.8, -2.2, -1.1), 4.6, (18, -32, 28), 16, 22),
        ((-0.6, -2.5, -1.2), 3.8, (-24, 42, -35), -20, 18),
        ((3.2, -0.5, -0.9), 5.2, (28, -48, 62), 22, -25),
        ((0.8, 1.5, -1.0), 4.8, (-15, -38, 14), -14, 30),
        ((-2.2, -1.2, -1.1), 4.2, (35, 28, -50), 18, -15),
        ((2.5, 3.8, -0.7), 5.8, (-22, -52, 40), 25, 20),
        ((-1.5, 3.2, -0.8), 5.0, (20, 44, -22), -18, 28),
        ((4.4, 2.2, -0.6), 5.5, (-30, -35, 75), 15, -22),
        ((0.2, -4.4, -1.15), 3.4, (22, -28, 12), 14, 16),
        ((2.9, -4.2, -1.05), 3.9, (-18, 36, -42), -16, 20),
        ((-2.8, -4.8, -1.00), 3.6, (28, 32, 55), 18, -18),
        ((1.1, 5.4, -0.4), 6.2, (-25, -45, 25), 24, 32),
        ((-0.4, 6.2, -0.2), 6.0, (18, 50, -18), -22, 26),
        ((3.6, 6.5, 0.1), 6.4, (-16, -55, 48), 20, -24),
        ((1.9, -5.8, -0.95), 3.2, (16, -42, 32), 12, 14),
        ((-1.9, -6.2, -0.85), 3.5, (-22, 38, -28), -15, 20),
        # denser collapsed-factory wreckage so the pit reads as a real industrial abyss
        ((3.9, -3.1, -1.10), 4.6, (-24, 41, -55), 26, -19),
        ((-3.3, -2.4, -1.02), 4.1, (31, -33, 47), -21, 24),
        ((0.9, -6.8, -1.18), 3.8, (18, 52, -31), 17, -14),
        ((4.7, -1.2, -0.72), 5.1, (-28, -47, 66), 23, 18),
        ((-4.5, 0.4, -0.68), 4.9, (22, 36, -58), -17, -26),
        ((2.2, 7.4, 0.22), 6.0, (-19, -51, 33), 21, 27),
        ((-1.2, 7.9, 0.10), 5.7, (26, 44, -25), -24, 21),
        ((5.3, 4.6, -0.35), 5.4, (-33, -39, 71), 19, -23),
        ((-5.1, 3.1, -0.55), 5.2, (29, 31, -44), -20, 25),
        ((0.4, -8.2, -1.22), 3.5, (14, -46, 29), 15, 17),
    ]
    for i, (loc, length, rot_deg, bend, twist) in enumerate(beam_specs):
        bm_obj = _create_twisted_i_beam(
            f"Abyss_TwistedIBeam_{i:02d}",
            length=length,
            width=0.22,
            height=0.28,
            flange_t=0.026,
            web_t=0.022,
            bend_deg=bend,
            twist_deg=twist,
            # alternate stained/rusted variants so the wreckage reads grimy, not uniform
            mat=mats["spike_steel"] if i % 3 == 0 else mats["rusted_steel"],
            col=col_abyss,
        )
        bm_obj.location = loc
        bm_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    # 5. Protruding Bent Rebar Clusters across the pit wreckage
    rebar_spots = [
        (1.5, -2.6, -1.55),
        (-1.2, -3.4, -1.50),
        (3.5, 0.9, -1.35),
        (0.4, 2.4, -1.50),
        (2.4, -4.0, -1.45),
        (-2.4, 1.5, -1.35),
        (4.1, -3.4, -1.48), (-3.6, -4.1, -1.52), (1.8, 4.8, -1.38),
        (-1.6, 5.6, -1.42), (4.8, 1.9, -1.30), (-4.2, -1.8, -1.44),
    ]
    for i, loc in enumerate(rebar_spots):
        _create_bent_rebar_cluster(f"Abyss_RebarCluster_{i:02d}", 9, Vector(loc), mats["rusted_steel"], col_abyss, seed=100 + i)

    # 6. Foreground Hero Shock Beat: Jagged Forged Steel Impaling Spike
    spike = build_foreground_impaling_spike(col_abyss, mats)
    return {"terrain": terrain, "spike": spike}
