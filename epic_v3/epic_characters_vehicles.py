"""
epic_characters_vehicles.py —
  * Zone 3: Colossal Capitalist Monolith (sculpted human_base_meshes anatomy,
    giant splayed grabbing hand, top_hat.glb + silk band, double-breasted Victorian
    overcoat, brass cufflinks/signet ring/pocket watch chain, matte-black face void,
    AgX-calibrated Crimson Eye Slits, feathered crimson brim haze, cigar ember)
  * Section 4: 20 MPFB2 Rigged Juvenile Child Workers (ages 7–11, 1:5.5 ratios,
    1912 ragged coats/knickers/suspenders/caps/boots + Geometry Nodes Hair Curves)
    placed across ALL 5 exact action groups!
  * Section 5: Sculptural Folded Paper Airplanes (Hero 3.0m glider + 3 squadron),
    3 Heroic Open Antique Hardcover Books (8K gold-stamped leather + 20 fanned
    curved 1909 McGuffey SSS pages + brass clasps), and 32 trailing loose pages.
"""
import importlib
import math
import os
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from epic_config import (
    ABYSS_FLOOR_Z,
    ASSET_ROOT,
    BASE_CHILD_BLEND,
    CAPITALIST_BASE,
    CAPITALIST_HAND_TARGET,
    CLIFF_LIP,
    FG_SPIKE_BASE,
    FG_SPIKE_TIP,
    HERO_JUMPER_POS,
    HERO_PLANE_POS,
    HERO_RESCUER_POS,
    asset_path,
    link_obj,
    recenter_mesh_to_origin,
    set_smooth,
)


# ==============================================================================
# HELPERS: APPEND HUMAN BASE MESHES & ENABLE MPFB2
# ==============================================================================

def _append_hbm_object(obj_name: str, new_name: str, col):
    """Append a mesh object cleanly from human_base_meshes_bundle.blend and recenter it."""
    blend_path = asset_path(
        "characters/human_base_meshes/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"
    )
    with bpy.data.libraries.load(blend_path, link=False) as (df, dt):
        if obj_name not in df.objects:
            raise KeyError(f"Object '{obj_name}' not found in human_base_meshes_bundle.blend")
        dt.objects = [obj_name]
    obj = dt.objects[0]
    obj.name = new_name
    obj.parent = None
    obj.location = (0, 0, 0)
    obj.rotation_euler = (0, 0, 0)
    obj.scale = (1, 1, 1)
    link_obj(obj, col)
    recenter_mesh_to_origin(obj, z_bottom=False)
    set_smooth(obj, True)
    return obj


def _enable_mpfb2():
    """Ensure MPFB2 extension is symlinked into Blender's user_default extensions & enabled."""
    try:
        # Locate Blender's active user extensions path automatically (works on Flatpak, Linux, Colab!)
        ext_root = Path(bpy.utils.user_resource("EXTENSIONS", path="user_default", create=True))
        mpfb_link = ext_root / "mpfb"
        mpfb_src = Path(asset_path("characters/mpfb2/src/mpfb"))
        if not mpfb_link.exists():
            try:
                mpfb_link.symlink_to(mpfb_src)
            except Exception:
                import shutil
                shutil.copytree(mpfb_src, mpfb_link, dirs_exist_ok=True)
        bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")

        def dyn(pkg, key):
            for m in list(sys.modules):
                if m.endswith(pkg):
                    return getattr(importlib.import_module(m), key)
            raise RuntimeError(f"MPFB2 module not loaded: {pkg}")

        return (
            dyn("mpfb.services.humanservice", "HumanService"),
            dyn("mpfb.services.targetservice", "TargetService"),
            dyn("mpfb.entities.objectproperties", "HumanObjectProperties"),
        )
    except Exception as e:
        print(f"WARN: MPFB2 enable failed ({e}); will use human_base_meshes child fallback.")
        return None


# ==============================================================================
# ZONE 3 — THE COLOSSAL CAPITALIST MONOLITH (LEFT CLIFF TOP)
# ==============================================================================

def _create_swept_tube(name, pts, radii, sides=16, mat=None, col=None):
    """Build a smooth organic tapered limb/coat-sleeve/chain tube along 3D points."""
    bm = bmesh.new()
    rings = []
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        p = Vector(pt)
        if idx == 0:
            tang = (Vector(pts[1]) - p).normalized()
        elif idx == len(pts) - 1:
            tang = (p - Vector(pts[-2])).normalized()
        else:
            tang = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        u = tang.cross(ref).normalized()
        v = tang.cross(u).normalized()
        ring = []
        for s in range(sides):
            a = 2.0 * math.pi * s / sides
            rx, ry = (rad if isinstance(rad, tuple) else (rad, rad))
            ring.append(bm.verts.new(p + u * (math.cos(a) * rx) + v * (math.sin(a) * ry)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            s2 = (s + 1) % sides
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    if col:
        link_obj(obj, col)
    return obj


def _build_capitalist_overcoat(root, mats, col):
    """
    Sculpt a menacing, broad-shouldered 1912 double-breasted Victorian robber-baron
    overcoat with cinched waist, structured shoulder pads, split billowing coat tails,
    sculpted cloth-fold displacement, thick peaked upturned lapels, brass buttons,
    heavy trousers, sculpted boots, and draped brass pocket-watch chain!
    """
    bm = bmesh.new()
    # Tailored Victorian silhouette (wide flared coat skirts -> cinched waist -> broad barrel chest -> squared shoulders -> high collar)
    rings_spec = [
        # (z, cx, cy, rx, ry, flare_back_x, shoulder_sq)
        (0.45, -0.45, 0.28, 1.06, 0.84, -0.66, 0.0),   # Wind-billowed coat hem tails sweeping left-back
        (1.05, -0.24, 0.16, 0.90, 0.72, -0.36, 0.0),
        (1.65, -0.02, 0.06, 0.74, 0.62, -0.10, 0.0),   # Cinched Victorian waist
        (2.25, 0.16, -0.04, 0.76, 0.62, -0.04, 0.0),   # Heavy chest
        (2.92, 0.38, -0.10, 0.90, 0.64, 0.0, 0.10),    # Forward-leaning upper torso
        (3.52, 0.56, -0.14, 0.96, 0.58, 0.0, 0.20),    # Crisp angular tailored overcoat shoulders (not bulbous!)
        (3.78, 0.64, -0.16, 0.74, 0.50, 0.0, 0.12),    # Heavy hunched trapezius collar slope
        (4.12, 0.68, -0.18, 0.52, 0.46, 0.0, 0.0),     # High stiff Victorian collar enclosing jaw/neck!
    ]
    sides = 44
    rings = []
    for rz_i, (z, cx, cy, rx, ry, flare, sh_sq) in enumerate(rings_spec):
        ring = []
        for s in range(sides):
            a = 2.0 * math.pi * s / sides
            ca, sa = math.cos(a), math.sin(a)
            # Heavy vertical wool drape pleats across lower skirt AND upper torso seams
            pleat = 1.0 + (0.095 * math.sin(a * 9.0 + rz_i * 0.5) + 0.045 * math.cos(a * 14.0) if rz_i <= 2 else 0.042 * math.sin(a * 11.0 + rz_i * 0.4))
            sq_boost = 1.0 + sh_sq * (abs(sa) ** 2.2)
            x = cx + ca * rx * pleat + (flare if ca < -0.15 else 0.0)
            y = cy + sa * ry * pleat * sq_boost
            z_v = z - (0.24 if (rz_i == len(rings_spec) - 1 and ca > 0.25 and sa < 0.15) else 0.0)
            if rz_i == 0 and ca < -0.82:
                z_v += 0.36
            ring.append(bm.verts.new((x, y, z_v)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            s2 = (s + 1) % sides
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.065)

    mesh = bpy.data.meshes.new("Capitalist_Overcoat_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    coat = bpy.data.objects.new("Capitalist_Overcoat", mesh)
    coat.parent = root
    coat.data.materials.append(mats["capitalist_wool"])
    sub = coat.modifiers.new("Subdiv", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    # Deep heavy wool cloth-fold displacement so the overcoat has unmistakable tactile folds
    tex_fold = bpy.data.textures.new("CapCoatFoldsTex", type="CLOUDS")
    tex_fold.noise_scale = 0.52
    tex_fold.noise_depth = 4
    disp = coat.modifiers.new("ClothFolds", "DISPLACE")
    disp.texture = tex_fold
    disp.strength = 0.075
    set_smooth(coat, True)
    link_obj(coat, col)

    # Wide Peaked Upturned Victorian Lapels & Stiff Collar framing his shadowed face
    lapel_l = _create_swept_tube(
        "Capitalist_Lapel_L",
        [(0.84, -0.58, 2.38), (1.02, -0.68, 3.18), (0.94, -0.58, 3.84), (0.58, -0.24, 4.06)],
        [(0.16, 0.05), (0.24, 0.06), (0.20, 0.06), (0.14, 0.05)],
        sides=12,
        mat=mats["capitalist_wool"],
        col=col,
    )
    lapel_l.parent = root
    lapel_r = _create_swept_tube(
        "Capitalist_Lapel_R",
        [(0.98, -0.18, 2.38), (1.18, -0.16, 3.18), (1.06, -0.06, 3.84), (0.64, 0.16, 4.06)],
        [(0.16, 0.05), (0.24, 0.06), (0.20, 0.06), (0.14, 0.05)],
        sides=12,
        mat=mats["capitalist_wool"],
        col=col,
    )
    lapel_r.parent = root

    # Dynamic striding/chasing earth-caked legs & massive muddy industrial boots
    leg_l = _create_swept_tube(
        "Capitalist_Leg_L",
        [(-0.26, 0.14, 1.48), (-0.54, 0.28, 0.76), (-0.78, 0.38, 0.08)],
        [0.34, 0.27, 0.23],
        sides=16,
        mat=mats["capitalist_dirt"],
        col=col,
    )
    leg_l.parent = root
    leg_r = _create_swept_tube(
        "Capitalist_Leg_R",
        [(0.32, -0.14, 1.45), (0.68, -0.30, 0.74), (0.94, -0.44, 0.08)],
        [0.35, 0.28, 0.23],
        sides=16,
        mat=mats["capitalist_dirt"],
        col=col,
    )
    leg_r.parent = root

    # Massive dirt-caked industrial boots stomping across coal & soot
    for side, loc in (("L", (-0.74, 0.34, 0.11)), ("R", (1.02, -0.48, 0.11))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0)
        boot = bpy.context.active_object
        boot.name = f"Capitalist_Boot_{side}"
        boot.parent = root
        boot.location = loc
        boot.scale = (0.38, 0.22, 0.15)
        boot.rotation_euler = (0.0, 0.0, math.radians(-18.0))
        boot.data.materials.append(mats["capitalist_dirt"])
        set_smooth(boot, True)
        link_obj(boot, col)

    # Billowing black coattail cape flaring backward (-X/+Y) to scream forward chasing speed!
    bm_cape = bmesh.new()
    nx_c, ny_c = 10, 8
    c_grid = []
    for ix in range(nx_c + 1):
        u = ix / nx_c  # 0 = shoulders/back, 1 = flying rear edge
        row = []
        for iy in range(ny_c + 1):
            v = iy / ny_c - 0.5  # -0.5..+0.5 across cape width
            x = -0.10 - u * 1.45
            y = 0.26 + v * (0.80 + 0.62 * u) + 0.16 * u
            flutter = 0.16 * math.sin(u * 4.5 + v * 6.0) * u
            z = 3.45 - (u ** 0.75) * 1.55 + flutter + 0.10 * (1.0 - abs(v) * 2.0)
            row.append(bm_cape.verts.new((x, y, z)))
        c_grid.append(row)
    for ix in range(nx_c):
        for iy in range(ny_c):
            bm_cape.faces.new((c_grid[ix][iy], c_grid[ix + 1][iy], c_grid[ix + 1][iy + 1], c_grid[ix][iy + 1]))
    bmesh.ops.recalc_face_normals(bm_cape, faces=bm_cape.faces)
    bmesh.ops.solidify(bm_cape, geom=bm_cape.faces[:], thickness=0.04)
    cape_mesh = bpy.data.meshes.new("Capitalist_BillowingCape_Mesh")
    bm_cape.to_mesh(cape_mesh)
    bm_cape.free()
    cape = bpy.data.objects.new("Capitalist_BillowingCape", cape_mesh)
    cape.parent = root
    cape.data.materials.append(mats["capitalist_wool"])
    set_smooth(cape, True)
    link_obj(cape, col)

    # Banknote-papered waistcoat V-inset bursting with money inside riveted steel lapels!
    bm_v = bmesh.new()
    v_pts = [(0.74, -0.58, 3.68), (0.92, -0.50, 3.66), (0.94, -0.60, 2.75), (0.76, -0.68, 2.75)]
    vf = bm_v.faces.new([bm_v.verts.new(p) for p in v_pts])
    uv_v = bm_v.loops.layers.uv.new("UVMap")
    v_uvs = [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)]
    for lp, uvc in zip(vf.loops, v_uvs):
        lp[uv_v].uv = uvc
    bmesh.ops.solidify(bm_v, geom=bm_v.faces[:], thickness=0.05)
    v_mesh = bpy.data.meshes.new("Capitalist_MoneyVest_Mesh")
    bm_v.to_mesh(v_mesh)
    bm_v.free()
    vest = bpy.data.objects.new("Capitalist_CrimsonVest", v_mesh)
    vest.parent = root
    vest.data.materials.append(mats["capitalist_money"])
    set_smooth(vest, True)
    link_obj(vest, col)

    # Draped Gold-Coin Pocket-Watch Chain & Minted Gold-Coin Buttons across steel torso
    chain_pts = []
    for k in range(15):
        u = k / 14.0
        cx = 0.22 + u * 0.72
        cy = -0.64 - 0.12 * math.sin(u * math.pi)
        cz = 2.02 - 0.28 * math.sin(u * math.pi)
        chain_pts.append((cx, cy, cz))
    chain = _create_swept_tube("Capitalist_WatchChain", chain_pts, [0.024] * len(chain_pts), sides=8, mat=mats["capitalist_gold_coin"], col=col)
    chain.parent = root

    for bi, bpos in enumerate([(0.68, -0.74, 2.55), (0.76, -0.72, 2.22), (0.86, -0.62, 2.58), (0.94, -0.60, 2.25)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.068, depth=0.022)
        btn = bpy.context.active_object
        btn.name = f"Capitalist_Button_{bi}"
        btn.parent = root
        btn.location = bpos
        btn.rotation_euler = (math.radians(78.0), 0.0, math.radians(-26.0))
        btn.data.materials.append(mats["capitalist_gold_coin"])
        link_obj(btn, col)

    return coat


def _build_capitalist_composite_layers(root, mats, col, rings_spec, hat_root, local_hand_pos, reach_vec, wrist_r):
    """
    Build tactile 3D geometry layers directly onto the Capitalist monolith so he unmistakably
    reads as forged out of:
      1. STEEL: riveted boiler-steel chestplate, angular shoulder pauldrons, steel collar/jaw guard,
         boot toe-caps, and protruding iron rivets catching furnace/sky highlights.
      2. COAL: jagged faceted anthracite boulders erupting from his back/shoulders, coat hems,
         furnace chest cleft, and top-hat brim.
      3. MONEY: crisp UV-mapped 1912 $100 dollar bills stuffed into chest/hatband and trailing off
         his coat tails & cuffs, plus minted gold coins encrusted across chest, belt & cuffs.
      4. DIRT: chunky mud/earth clods caked across boots, lower coat hems, joints, and brim.
    """
    rng = random.Random(191209)

    # --- 1. COHERENT RIVETED STEEL BREASTPLATE CUIRASS & CURVED PAULDRONS (zero protruding blocks!) ---
    bm_st = bmesh.new()
    # Sleek upper riveted boiler-steel breastplate hugging the chest cleanly
    band_defs = [
        (3.42, 0.54, -0.14, 1.10, 0.68, -1.55, 0.15, 0.50),
        (2.96, 0.38, -0.10, 1.00, 0.74, -1.65, 0.10, 0.52),
    ]
    for (bz, bcx, bcy, brx, bry, a0, a1, bh) in band_defs:
        na = 14
        bot_v, top_v = [], []
        for ia in range(na + 1):
            a = a0 + (a1 - a0) * (ia / na)
            ca, sa = math.cos(a), math.sin(a)
            bot_v.append(bm_st.verts.new((bcx + ca * brx, bcy + sa * bry, bz - bh * 0.5)))
            top_v.append(bm_st.verts.new((bcx + ca * (brx + 0.025), bcy + sa * (bry + 0.025), bz + bh * 0.5)))
        b_faces = []
        for ia in range(na):
            b_faces.append(bm_st.faces.new((bot_v[ia], bot_v[ia + 1], top_v[ia + 1], top_v[ia])))
        bmesh.ops.solidify(bm_st, geom=b_faces, thickness=0.045)

    # Flush curved shoulder caps hugging upper coat contour
    for px, py, pz, ry in ((0.76, -0.48, 3.56, 0.28), (0.34, 0.22, 3.52, -0.22)):
        ret = bmesh.ops.create_icosphere(bm_st, subdivisions=2, radius=1.0)
        for v in ret["verts"]:
            vx = v.co.x * 0.34
            vy = v.co.y * 0.32
            vz = max(-0.04, v.co.z) * 0.26
            ca, sa = math.cos(ry), math.sin(ry)
            v.co = Vector((px + vx * ca - vz * sa, py + vy, pz + vx * sa + vz * ca))

    # Steel rivets along chest plate seams & forearm cuff
    rivet_locs = [
        (0.84, -0.62, 3.58), (0.98, -0.54, 3.54), (1.08, -0.42, 3.48),
        (0.76, -0.72, 3.12), (0.92, -0.64, 3.10), (1.04, -0.48, 3.06),
        (0.50, -0.32, 3.80), (0.64, -0.44, 3.82), (0.86, -0.48, 3.78),
    ] + [tuple((wrist_r + reach_vec * (0.04 * i) + Vector((0.0, -0.17, 0.05 * math.sin(i * 1.4))))) for i in range(4)]
    for rx, ry, rz in rivet_locs:
        ret_r = bmesh.ops.create_icosphere(bm_st, subdivisions=1, radius=0.032)
        for v in ret_r["verts"]:
            v.co += Vector((rx, ry, rz))

    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    st_mesh = bpy.data.meshes.new("Capitalist_SteelArmor_Mesh")
    bm_st.to_mesh(st_mesh)
    bm_st.free()
    st_obj = bpy.data.objects.new("Capitalist_SteelArmor", st_mesh)
    st_obj.parent = root
    st_obj.data.materials.append(mats["capitalist_steel"])
    link_obj(st_obj, col)

    # --- 2. COHESIVE BURNING ANTHRACITE COAL CORE (hunched collar/back & furnace chest hearth) ---
    bm_c = bmesh.new()
    coal_clusters = [
        # Hunched upper spine & back shoulder furnace hump
        ((-0.34, 0.16), (-0.10, 0.42), (2.95, 3.88), 36, (0.22, 0.38)),
        # Glowing furnace hearth packed into open chest between riveted steel plates
        ((0.74, 0.96), (-0.64, -0.42), (2.75, 3.48), 24, (0.12, 0.20)),
        # Right/left collar cleft coal embers framing iron jaw
        ((0.46, 0.88), (-0.54, 0.05), (3.62, 3.96), 14, (0.11, 0.18)),
        # Lower waist/belt coal seam
        ((-0.25, 0.45), (-0.55, 0.25), (1.75, 2.35), 14, (0.14, 0.22)),
    ]
    for (xr, yr, zr, count, sr) in coal_clusters:
        for _ in range(count):
            cx = rng.uniform(*xr)
            cy = rng.uniform(*yr)
            cz = rng.uniform(*zr)
            rad = rng.uniform(*sr)
            ret = bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=rad)
            rot = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))).to_matrix()
            sx, sy, sz = rng.uniform(0.75, 1.35), rng.uniform(0.65, 1.25), rng.uniform(0.75, 1.45)
            for v in ret["verts"]:
                p = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
                p = rot @ p
                # Sharp cleavage plane fracture
                p *= 1.0 + 0.32 * math.sin(p.x * 16.0 + p.z * 11.0)
                v.co = Vector((cx, cy, cz)) + p
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    c_mesh = bpy.data.meshes.new("Capitalist_CoalChunks_Mesh")
    bm_c.to_mesh(c_mesh)
    bm_c.free()
    c_obj = bpy.data.objects.new("Capitalist_CoalChunks", c_mesh)
    c_obj.parent = root
    c_obj.data.materials.append(mats["capitalist_coal"])
    link_obj(c_obj, col)

    # --- 3. MONEY: CRUMPLED & FLUTTERING 1912 DOLLAR BILLS + MINTED GOLD COINS ---
    bm_m = bmesh.new()
    uv_m = bm_m.loops.layers.uv.new("UVMap")

    def _add_bill(center, rot_eul, bw=0.42, bh=0.20, curl=0.06, crinkle=0.025):
        nx_b, ny_b = 4, 2
        rot_m = Euler(rot_eul).to_matrix()
        c_vec = Vector(center)
        ph = rng.uniform(0.0, 6.28)
        grid = []
        for ix in range(nx_b + 1):
            u = ix / nx_b
            row = []
            for iy in range(ny_b + 1):
                v = iy / ny_b
                lx = (u - 0.5) * bw
                ly = (v - 0.5) * bh
                lz = curl * math.sin(u * math.pi * 1.4 + ph) + crinkle * math.cos(u * 9.0 + v * 5.0 + ph)
                wp = c_vec + (rot_m @ Vector((lx, ly, lz)))
                row.append((bm_m.verts.new(wp), (u, v)))
            grid.append(row)
        for ix in range(nx_b):
            for iy in range(ny_b):
                v00, u00 = grid[ix][iy]
                v10, u10 = grid[ix + 1][iy]
                v11, u11 = grid[ix + 1][iy + 1]
                v01, u01 = grid[ix][iy + 1]
                f = bm_m.faces.new((v00, v10, v11, v01))
                for lp, uvc in zip(f.loops, (u00, u10, u11, u01)):
                    lp[uv_m].uv = uvc

    # Curled $100 bills tucked snugly around hatband & wrist cuff (no wide sideways flaps!)
    for bi in range(6):
        bx = 0.62 + rng.uniform(-0.08, 0.10)
        by = -0.68 + rng.uniform(-0.06, 0.06)
        bz = 2.25 + rng.uniform(-0.15, 0.55)
        _add_bill((bx, by, bz), (1.35, rng.uniform(-0.2, 0.2), rng.uniform(-0.35, 0.15)), bw=0.32, bh=0.16, curl=0.05)

    # Bills stuffed snugly inside top-hat band
    for hi in range(9):
        ang = -2.2 + hi * 0.52
        hx = 0.72 + math.cos(ang) * 0.44
        hy = -0.22 + math.sin(ang) * 0.44
        hz = 4.65 + rng.uniform(-0.03, 0.08)
        _add_bill((hx, hy, hz), (rng.uniform(0.95, 1.45), rng.uniform(-0.35, 0.35), ang - 1.57), bw=0.34, bh=0.17)

    # Subtle trailing bills flowing directly with rear coat hem (hugging the coat curve!)
    for ci in range(8):
        u = ci / 7.0
        cx = -0.15 - u * 0.85 + rng.uniform(-0.10, 0.10)
        cy = 0.16 + rng.uniform(-0.25, 0.30)
        cz = 2.85 - u * 1.10 + rng.uniform(-0.12, 0.14)
        _add_bill((cx, cy, cz), (rng.uniform(1.1, 1.6), rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4)), bw=0.34, bh=0.17, curl=0.05)
    for wi in range(4):
        wp = wrist_r - reach_vec * (0.14 * wi) + Vector((rng.uniform(-0.08, 0.08), -0.17, rng.uniform(-0.12, 0.12)))
        _add_bill(wp, (rng.uniform(1.0, 1.7), rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4)), bw=0.30, bh=0.15)

    bmesh.ops.solidify(bm_m, geom=bm_m.faces[:], thickness=0.008)
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    m_mesh = bpy.data.meshes.new("Capitalist_DollarBills_Mesh")
    bm_m.to_mesh(m_mesh)
    bm_m.free()
    m_obj = bpy.data.objects.new("Capitalist_DollarBills", m_mesh)
    m_obj.parent = root
    m_obj.data.materials.append(mats["capitalist_money"])
    set_smooth(m_obj, True)
    link_obj(m_obj, col)

    # Encrusted Minted Gold Coins across chest seam, sash, watch chain, collar, boots & hatband
    bm_g = bmesh.new()
    for gi in range(72):
        if gi < 26:
            # Chest & coat lapel gold coin cascade
            gx = rng.uniform(0.55, 1.06)
            gy = rng.uniform(-0.76, -0.44)
            gz = rng.uniform(2.00, 3.85)
        elif gi < 44:
            # Encircling tall hatband
            ang = rng.uniform(-3.14, 3.14)
            gx = 0.72 + math.cos(ang) * 0.44
            gy = -0.22 + math.sin(ang) * 0.44
            gz = rng.uniform(4.56, 4.74)
        elif gi < 58:
            # Belt / waist coin crust
            ang = rng.uniform(-1.9, 0.25)
            gx = 0.08 + math.cos(ang) * 0.80
            gy = 0.02 + math.sin(ang) * 0.66
            gz = rng.uniform(1.62, 1.98)
        else:
            # Right cuff / left sleeve coins
            gx, gy, gz = tuple(wrist_r + Vector((rng.uniform(-0.15, 0.15), -0.18, rng.uniform(-0.18, 0.18))))
        rad = rng.uniform(0.044, 0.072)
        ret = bmesh.ops.create_cone(
            bm_g,
            cap_ends=True,
            cap_tris=False,
            segments=14,
            radius1=rad,
            radius2=rad,
            depth=0.018,
        )
        rot = Euler((rng.uniform(0.8, 2.2), rng.uniform(-0.5, 0.5), rng.uniform(-0.9, 0.9))).to_matrix()
        for v in ret["verts"]:
            v.co = (rot @ v.co) + Vector((gx, gy, gz))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    g_mesh = bpy.data.meshes.new("Capitalist_GoldCoins_Mesh")
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    g_obj = bpy.data.objects.new("Capitalist_GoldCoins", g_mesh)
    g_obj.parent = root
    g_obj.data.materials.append(mats["capitalist_gold_coin"])
    link_obj(g_obj, col)

    # --- 4. CAKED DIRT & INDUSTRIAL MUD CLODS ---
    bm_d = bmesh.new()
    dirt_zones = [
        # Heavy mud-caked boots & shins
        ((-1.08, -0.35), (0.08, 0.62), (0.04, 0.72), 20, (0.14, 0.28)),
        ((0.62, 1.38), (-0.75, -0.22), (0.04, 0.76), 20, (0.14, 0.28)),
        # Lower coat skirt mud & soil spatter
        ((-1.15, 0.45), (-0.65, 0.65), (0.38, 1.45), 26, (0.12, 0.24)),
        # Grimy earth crust packed on collar/jaw/elbows/hat brim
        ((0.40, 1.05), (-0.52, 0.15), (3.85, 4.65), 14, (0.08, 0.16)),
    ]
    for (xr, yr, zr, count, sr) in dirt_zones:
        for _ in range(count):
            dx = rng.uniform(*xr)
            dy = rng.uniform(*yr)
            dz = rng.uniform(*zr)
            rad = rng.uniform(*sr)
            ret = bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=rad)
            rot = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))).to_matrix()
            sx, sy, sz = rng.uniform(0.7, 1.4), rng.uniform(0.7, 1.4), rng.uniform(0.45, 0.95)
            for v in ret["verts"]:
                p = rot @ Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
                p *= 1.0 + 0.35 * math.sin(p.x * 14.0 + p.y * 12.0) * math.cos(p.z * 13.0)
                v.co = Vector((dx, dy, dz)) + p
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    d_mesh = bpy.data.meshes.new("Capitalist_DirtClods_Mesh")
    bm_d.to_mesh(d_mesh)
    bm_d.free()
    d_obj = bpy.data.objects.new("Capitalist_DirtClods", d_mesh)
    d_obj.parent = root
    d_obj.data.materials.append(mats["capitalist_dirt"])
    set_smooth(d_obj, True)
    link_obj(d_obj, col)

    # Return composite part refs + rings_spec usage preserved cleanly
    _ = rings_spec
    return {
        "steel": st_obj,
        "coal": c_obj,
        "money": m_obj,
        "coins": g_obj,
        "dirt": d_obj,
    }


def build_capitalist_monolith(col_cap, col_vol, mats):
    """
    ZONE 3 — Colossal Capitalist Robber Baron violently chasing children across the
    left cliff plateau: hunched forward +14 deg in pursuit, billowing coattails, giant
    left talon snatching down at the fleeing runners, giant right talon lunging across
    the chasm after the jumping child, scowling brow, snarling teeth, handlebar mustache,
    clenched glowing cigar, and blazing crimson eye slits!
    """
    root = bpy.data.objects.new("Capitalist_Monolith_Root", None)
    root.location = CAPITALIST_BASE
    root.rotation_euler = (math.radians(6.0), math.radians(14.0), math.radians(-2.0))
    root.scale = (0.86, 0.86, 0.86)
    link_obj(root, col_cap)
    bpy.context.view_layer.update()

    # 1. Heavy Sculpted Victorian Overcoat, Striding Legs, Billowing Cape & Watch Chain
    coat = _build_capitalist_overcoat(root, mats, col_cap)

    # 2. Sculpted Anatomy: Head turned hungrily toward leaping child & camera, pitched down in scowl!
    head = _append_hbm_object("GEO-head_sculpting_realistic", "Capitalist_SculptedHead", col_cap)
    head.parent = root
    head.scale = (2.32, 2.32, 2.38)
    head.location = (0.72, -0.22, 4.18)
    head.rotation_euler = (math.radians(-12.0), math.radians(6.0), math.radians(22.0))
    head.data.materials.clear()
    head.data.materials.append(mats["capitalist_skin"])

    # Tight upper eye-socket shadow cavity tucked strictly under the brow
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0)
    void_shell = bpy.context.active_object
    void_shell.name = "Capitalist_FaceVoidShell"
    void_shell.parent = root
    void_shell.location = (0.82, -0.39, 4.28)
    void_shell.scale = (0.22, 0.14, 0.08)
    void_shell.rotation_euler = (math.radians(-10.0), math.radians(4.0), math.radians(22.0))
    void_shell.data.materials.append(mats["face_void"])
    set_smooth(void_shell, True)
    link_obj(void_shell, col_cap)

    # Deep furrowed V-shaped scowling brow ridges overhanging the crimson eye slits
    for side in (-1.0, 1.0):
        brow = _create_swept_tube(
            f"Capitalist_ScowlBrow_{'L' if side > 0 else 'R'}",
            [(0.86 + side * 0.02, -0.57, 4.29), (0.86 + side * 0.14, -0.52, 4.36)],
            [0.028, 0.024],
            sides=10,
            mat=mats["capitalist_skin"],
            col=col_cap,
        )
        brow.parent = root

    # 3. AGX-CALIBRATED PREDATORY CRIMSON EYE SLITS glaring out beneath the scowl brow!
    bm_eye = bmesh.new()
    for side in (-1.0, 1.0):
        inner = Vector((side * 0.024, -0.02, -0.015))
        mid_top = Vector((side * 0.080, -0.01, 0.015))
        mid_bot = Vector((side * 0.078, -0.01, -0.009))
        outer = Vector((side * 0.140, 0.012, 0.030))
        v_in = bm_eye.verts.new(inner)
        v_out = bm_eye.verts.new(outer)
        v_mt_f = bm_eye.verts.new(mid_top + Vector((0, -0.014, 0)))
        v_mb_f = bm_eye.verts.new(mid_bot + Vector((0, -0.014, 0)))
        v_mt_b = bm_eye.verts.new(mid_top + Vector((0, 0.014, 0)))
        v_mb_b = bm_eye.verts.new(mid_bot + Vector((0, 0.014, 0)))
        bm_eye.faces.new((v_in, v_mb_f, v_mt_f))
        bm_eye.faces.new((v_mt_f, v_mb_f, v_out))
        bm_eye.faces.new((v_in, v_mt_b, v_mb_b))
        bm_eye.faces.new((v_mt_b, v_out, v_mb_b))
    bmesh.ops.recalc_face_normals(bm_eye, faces=bm_eye.faces)
    eye_mesh = bpy.data.meshes.new("Baron_EyeSlits_Mesh")
    bm_eye.to_mesh(eye_mesh)
    bm_eye.free()

    eye_obj = bpy.data.objects.new("Baron_EyeSlits", eye_mesh)
    eye_obj.parent = root
    eye_obj.location = (0.87, -0.58, 4.24)
    eye_obj.rotation_euler = (math.radians(-10.0), math.radians(4.0), math.radians(22.0))
    eye_obj.scale = (1.38, 1.0, 1.38)
    eye_obj.data.materials.append(mats["crimson_eyes"])
    link_obj(eye_obj, col_cap)

    # Subtle feathered crimson eye aura strictly around the sockets
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    haze = bpy.context.active_object
    haze.name = "Capitalist_CrimsonBrimHaze"
    haze.parent = root
    haze.location = (0.87, -0.55, 4.24)
    haze.scale = (0.24, 0.18, 0.10)
    haze.data.materials.append(mats["brim_haze"])
    link_obj(haze, col_vol)

    # Curled 1912 Robber-Baron Handlebar Mustache + Snarling Mouth Cavity + Bared Crooked Teeth
    must_pts = [
        (0.72, -0.56, 4.11), (0.78, -0.60, 4.07), (0.86, -0.62, 4.09),
        (0.94, -0.58, 4.07), (1.02, -0.52, 4.11),
    ]
    mustache = _create_swept_tube(
        "Capitalist_Mustache",
        must_pts,
        [0.015, 0.034, 0.030, 0.034, 0.015],
        sides=10,
        mat=mats["hair_dark"],
        col=col_cap,
    )
    mustache.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0)
    mouth_void = bpy.context.active_object
    mouth_void.name = "Capitalist_MouthVoid"
    mouth_void.parent = root
    mouth_void.location = (0.86, -0.58, 4.02)
    mouth_void.scale = (0.105, 0.060, 0.044)
    mouth_void.rotation_euler = (math.radians(-10.0), 0.0, math.radians(22.0))
    mouth_void.data.materials.append(mats["face_void"])
    link_obj(mouth_void, col_cap)

    # Bared crooked upper & lower teeth snarling around the cigar
    bm_t = bmesh.new()
    for ti in range(-3, 4):
        tx = 0.86 + ti * 0.023
        ty = -0.605 + abs(ti) * 0.008
        for row_z, h_sign in ((4.038, -1.0), (3.998, 1.0)):
            ret = bmesh.ops.create_cube(bm_t, size=1.0)
            for v in ret["verts"]:
                v.co.x = v.co.x * 0.017 + tx
                v.co.y = v.co.y * 0.015 + ty
                v.co.z = v.co.z * 0.019 + row_z + h_sign * 0.002
    teeth_mesh = bpy.data.meshes.new("Capitalist_SnarlTeeth_Mesh")
    bm_t.to_mesh(teeth_mesh)
    bm_t.free()
    teeth_obj = bpy.data.objects.new("Capitalist_SnarlTeeth", teeth_mesh)
    teeth_obj.parent = root
    teeth_obj.data.materials.append(mats["ivory_teeth"])
    link_obj(teeth_obj, col_cap)

    # Clenched Thick Cigar & Glowing Ember
    cigar = _create_swept_tube(
        "Capitalist_Cigar",
        [(0.91, -0.57, 4.01), (1.09, -0.72, 3.96)],
        [0.025, 0.022],
        sides=10,
        mat=mats["child_boots"],
        col=col_cap,
    )
    cigar.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.026)
    ember = bpy.context.active_object
    ember.name = "Capitalist_CigarEmber"
    ember.parent = root
    ember.location = (1.10, -0.73, 3.96)
    ember.data.materials.append(mats["cigar_ember"])
    link_obj(ember, col_cap)

    # 4. Imported Tall Victorian Top Hat (top_hat.glb)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=asset_path("polyhaven/top_hat/top_hat.glb"))
    hat_objs = [o for o in bpy.data.objects if o not in before]
    hat_root = bpy.data.objects.new("Capitalist_TopHat_Root", None)
    hat_root.parent = root
    hat_root.location = (0.72, -0.22, 4.88)
    hat_root.rotation_euler = (math.radians(4.0), math.radians(4.0), math.radians(22.0))
    hat_root.scale = (0.42, 0.42, 0.56)
    link_obj(hat_root, col_cap)
    for ho in hat_objs:
        if ho.parent is None:
            ho.parent = hat_root
        if ho.type == "MESH":
            ho.data.materials.clear()
            ho.data.materials.append(mats["tophat_black"])
            set_smooth(ho, True)
        link_obj(ho, col_cap)

    # Dark crimson-black silk hatband catching cold rim light
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.02, depth=0.34)
    band = bpy.context.active_object
    band.name = "Capitalist_TopHatSilkBand"
    band.parent = hat_root
    band.location = (0.0, 0.0, -0.44)
    band.data.materials.append(mats["tophat_crimson_band"])
    set_smooth(band, True)
    link_obj(band, col_cap)

    # 5. MASSIVE OUTSTRETCHED LUNGING ARM & SEAMLESS SCULPTED GRABBING HAND (ZERO WRIST GAP!)
    inv_root = root.matrix_world.inverted()
    local_hand_pos = inv_root @ CAPITALIST_HAND_TARGET
    reach_vec = ((inv_root.to_3x3() @ (HERO_JUMPER_POS - CAPITALIST_HAND_TARGET))).normalized()

    sh_r = Vector((1.05, -0.28, 3.45))
    # Bend elbow authentically slightly down-and-back before driving straight into the clutching wrist!
    wrist_r = local_hand_pos - reach_vec * 0.34
    elbow_r = sh_r.lerp(wrist_r, 0.48) + Vector((-0.18, -0.26, -0.42))

    arm_pts = []
    arm_rads = []
    spine_pts = [sh_r, sh_r.lerp(elbow_r, 0.50), elbow_r, elbow_r.lerp(wrist_r, 0.55), wrist_r, wrist_r + reach_vec * 0.14]
    spine_rads = [0.40, 0.34, 0.29, 0.25, 0.22, 0.20]
    for idx in range(len(spine_pts) - 1):
        p0, p1 = spine_pts[idx], spine_pts[idx + 1]
        r0, r1 = spine_rads[idx], spine_rads[idx + 1]
        for sub_i in range(4):
            t = sub_i / 4.0
            arm_pts.append(p0.lerp(p1, t))
            # Subtle accordion cloth-crease waves near elbow/forearm
            fold_w = 0.016 * math.sin((idx * 4 + sub_i) * 1.9) if 1 <= idx <= 3 else 0.0
            arm_rads.append((r0 + (r1 - r0) * t) + fold_w)
    arm_pts.append(spine_pts[-1])
    arm_rads.append(spine_rads[-1])

    arm_r = _create_swept_tube(
        "Capitalist_LungingArm_R",
        arm_pts,
        arm_rads,
        sides=28,
        mat=mats["capitalist_wool"],
        col=col_cap,
    )
    arm_r.parent = root
    sub_arm = arm_r.modifiers.new("Subdiv", "SUBSURF")
    sub_arm.levels = 1
    sub_arm.render_levels = 2
    tex_arm = bpy.data.textures.new("CapSleeveWrinkleTex", type="CLOUDS")
    tex_arm.noise_scale = 0.22
    tex_arm.noise_depth = 5
    disp_arm = arm_r.modifiers.new("SleeveFolds", "DISPLACE")
    disp_arm.texture = tex_arm
    disp_arm.strength = 0.055

    # Dark tailored coat cuff + recessed sallow wrist seam joining cleanly into grabbing hand
    cuff = _create_swept_tube(
        "Capitalist_Cuff_R",
        [wrist_r + reach_vec * 0.03, local_hand_pos - reach_vec * 0.10],
        [0.18, 0.15],
        sides=16,
        mat=mats["capitalist_wool"],
        col=col_cap,
    )
    cuff.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.055)
    cufflink = bpy.context.active_object
    cufflink.name = "Capitalist_BrassCufflink"
    cufflink.parent = root
    cufflink.location = wrist_r + reach_vec * 0.08 + Vector((0.0, -0.18, -0.02))
    cufflink.data.materials.append(mats["tarnished_brass"])
    link_obj(cufflink, col_cap)

    # Sculpted Realistic Hand (Hand  - Realistic from human_base_meshes_bundle.blend)
    hand = _append_hbm_object("Hand  - Realistic", "Capitalist_GrabbingHand", col_cap)
    hand.parent = root
    # Scale huge (~0.96m long!) & orient fingers clutching directly toward HERO_JUMPER_POS!
    hand.scale = (3.30, 3.30, 3.40)
    hand.location = local_hand_pos + reach_vec * 0.04
    hand.rotation_mode = "QUATERNION"
    q_align = Vector((0, 0, 1)).rotation_difference(reach_vec)
    q_roll = Euler((0.0, 0.0, math.radians(-22.0))).to_quaternion()
    hand.rotation_quaternion = q_align @ q_roll
    # Curve fingers inward slightly into a menacing grasping claw via Simple Deform Bend!
    bend = hand.modifiers.new("ClawCurl", "SIMPLE_DEFORM")
    bend.deform_method = "BEND"
    bend.deform_axis = "X"
    bend.angle = math.radians(42.0)
    hand.data.materials.clear()
    hand.data.materials.append(mats["capitalist_skin"])

    # Tarnished Brass Signet Ring flashing on the grabbing hand!
    bpy.ops.mesh.primitive_torus_add(major_radius=0.058, minor_radius=0.019, major_segments=18, minor_segments=8)
    ring = bpy.context.active_object
    ring.name = "Capitalist_SignetRing"
    ring.parent = root
    ring.location = local_hand_pos + reach_vec * 0.18 + Vector((0.0, -0.08, 0.04))
    ring.rotation_euler = (math.radians(75), math.radians(20), math.radians(30))
    ring.data.materials.append(mats["tarnished_brass"])
    link_obj(ring, col_cap)

    # Secondary Left Arm & Giant Talon Claw snatching aggressively DOWNWARD at the fleeing Cliff Runners!
    arm_l = _create_swept_tube(
        "Capitalist_Arm_L",
        [(0.28, -0.28, 3.42), (0.64, -0.68, 2.55), (1.18, -1.04, 1.62)],
        [0.42, 0.32, 0.22],
        sides=20,
        mat=mats["capitalist_wool"],
        col=col_cap,
    )
    arm_l.parent = root
    sub_arml = arm_l.modifiers.new("Subdiv", "SUBSURF")
    sub_arml.levels = 1
    sub_arml.render_levels = 2
    disp_arml = arm_l.modifiers.new("SleeveFolds", "DISPLACE")
    disp_arml.texture = tex_arm
    disp_arml.strength = 0.045

    hand_l = _append_hbm_object("Hand  - Realistic", "Capitalist_GrabbingHand_L", col_cap)
    hand_l.parent = root
    hand_l.scale = (2.85, 2.85, 2.95)
    hand_l.location = Vector((1.28, -1.12, 1.48))
    hand_l.rotation_mode = "QUATERNION"
    reach_l = Vector((0.45, -0.35, -0.82)).normalized()
    hand_l.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(reach_l) @ Euler((0.0, 0.0, math.radians(35.0))).to_quaternion()
    bend_l = hand_l.modifiers.new("ClawCurl", "SIMPLE_DEFORM")
    bend_l.deform_method = "BEND"
    bend_l.deform_axis = "X"
    bend_l.angle = math.radians(48.0)
    hand_l.data.materials.clear()
    hand_l.data.materials.append(mats["capitalist_skin"])

    # 6. Composite Steel / Coal / Money / Dirt 3D anatomy crust & billowing cash/coal!
    comp = _build_capitalist_composite_layers(root, mats, col_cap, None, hat_root, local_hand_pos, reach_vec, wrist_r)

    bpy.context.view_layer.update()
    return {
        "root": root,
        "coat": coat,
        "head": head,
        "teeth": teeth_obj,
        "mustache": mustache,
        "void_shell": void_shell,
        "eyes": eye_obj,
        "haze": haze,
        "hat_root": hat_root,
        "hand": hand,
        "steel": comp["steel"],
        "coal": comp["coal"],
        "money": comp["money"],
        "coins": comp["coins"],
        "dirt": comp["dirt"],
        "cigar_world": root.matrix_world @ ember.location,
        "head_world": root.matrix_world @ head.location,
    }


# ==============================================================================
# SECTION 4 — 20 MPFB2 RIGGED JUVENILE CHILD WORKERS ACROSS ALL 5 ACTION GROUPS
# ==============================================================================

def _bind_object_to_bone_via_armature(obj, rig, bone_name: str):
    """
    Bind a rigid mesh/accessory built in rest-pose character coordinates cleanly to `rig`
    using an ARMATURE modifier weighted 1.0 to `bone_name`!
    Eliminates Blender BONE-parenting tail-offset bugs completely so caps, hair & eyeballs
    hug the skull with sub-millimeter anatomical precision on EVERY pose!
    """
    if not rig:
        return
    obj.parent = rig
    if obj.type == "MESH":
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("RigBind", "ARMATURE")
        mod.object = rig


def _add_child_garments_to_rig(human_mesh, rig, idx, mats, col, has_cap=True, coat_whip=0.0):
    """
    Adapt the single local MPFB2 BaseChild mesh to each child worker with:
    - Real 1912 working-class material zones directly on the anatomical body mesh
      (grimy skin on face/neck/forearms/hands, torn shirt, trousers, leather boots)
    - Sleek, form-fitting open 1912 ragged wool vest/jacket + leather belt (never balloon tubes!)
    - Real 3D glossy eyeballs seated in exact eye.L / eye.R sockets
    - Anatomically seated 1912 Newsboy Flat Cap OR sculpted scalp-hugging wind-swept hair
    """
    wool_choices = [
        mats["child_wool_charcoal"],
        mats["child_wool_brown"],
        mats["child_wool_slate"],
        mats["child_wool_olive"],
        mats["child_wool_ochre"],
    ]
    hair_choices = [mats["hair_dark"], mats["hair_brown"], mats["hair_dirty_blond"]]
    skin_choices = [
        mats["child_skin_a"],
        mats["child_skin_b"],
        mats.get("child_skin_c", mats["child_skin_a"]),
        mats.get("child_skin_d", mats["child_skin_b"]),
    ]
    skin_mat = skin_choices[idx % len(skin_choices)]
    coat_mat = wool_choices[idx % len(wool_choices)]
    pants_mat = wool_choices[(idx + 2) % len(wool_choices)]
    cap_mat = wool_choices[(idx + 3) % len(wool_choices)]
    hair_mat = hair_choices[idx % len(hair_choices)]

    # Identify real visible body vertices (use 'body' VG if present, else exclude HelperGeometry)
    body_vg = human_mesh.vertex_groups.get("body")
    helper_vg = human_mesh.vertex_groups.get("HelperGeometry")
    helper_verts = set()
    if helper_vg:
        hi = helper_vg.index
        for v in human_mesh.data.vertices:
            if any(g.group == hi and g.weight > 0.1 for g in v.groups):
                helper_verts.add(v.index)
    elif body_vg:
        bi = body_vg.index
        for v in human_mesh.data.vertices:
            if not any(g.group == bi and g.weight > 0.1 for g in v.groups):
                helper_verts.add(v.index)

    body_zs = [v.co.z for v in human_mesh.data.vertices if v.index not in helper_verts]
    z_min, z_max = (min(body_zs), max(body_zs)) if body_zs else (0.0, 1.268)
    h = max(0.01, z_max - z_min)

    # Assign multi-material slots directly onto the realistic BaseChild mesh
    # Leaves head, neck, forearms (|x| >= 0.25), and hands/fingers as real grimy skin!
    human_mesh.data.materials.clear()
    human_mesh.data.materials.append(skin_mat)                   # 0: photorealistic grimy skin
    human_mesh.data.materials.append(mats["child_shirt_grime"])  # 1: torn grimy linen shirt
    human_mesh.data.materials.append(pants_mat)                  # 2: trousers
    human_mesh.data.materials.append(mats["child_boots"])        # 3: boots

    for poly in human_mesh.data.polygons:
        c = poly.center
        zn = (c.z - z_min) / h
        ax = abs(c.x)
        if zn < 0.11:
            poly.material_index = 3
        elif zn < 0.50:
            poly.material_index = 2
        elif zn < 0.78 and ax < 0.25:
            poly.material_index = 1
        else:
            poly.material_index = 0

    rng = random.Random(300 + idx)

    def make_rigged_shell(suffix, mat, zn_lo, zn_hi, ax_max, inflate_xy, thickness, fold_amp, skirt_flare=0.0, open_front=False):
        sh = human_mesh.copy()
        sh.data = human_mesh.data.copy()
        sh.name = f"{human_mesh.name}_{suffix}"
        for m in list(sh.modifiers):
            if m.type == "MASK":
                sh.modifiers.remove(m)
        link_obj(sh, col)

        bm = bmesh.new()
        bm.from_mesh(sh.data)
        bm.verts.ensure_lookup_table()
        del_faces = []
        for f in bm.faces:
            if any(v.index in helper_verts for v in f.verts):
                del_faces.append(f)
                continue
            c = f.calc_center_median()
            zn = (c.z - z_min) / h
            ax = abs(c.x)
            keep = (zn_lo <= zn <= zn_hi) and (ax <= ax_max)
            # Keep vest/jacket open down the center chest (-Y) so shirt & neck anatomy stay visible!
            if open_front and c.y < -0.02 and ax < 0.068:
                keep = False
            if not keep:
                del_faces.append(f)
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")

        bm.normal_update()
        for v in bm.verts:
            zn = (v.co.z - z_min) / h
            fold = fold_amp * (math.sin(v.co.z * 42.0 + idx) * 0.6 + math.cos(v.co.x * 28.0 + v.co.y * 24.0) * 0.4)
            v.co += v.normal * (inflate_xy + fold)
            if skirt_flare > 0.0 and zn < (zn_lo + 0.14):
                fl = ((zn_lo + 0.14) - zn) / 0.14
                v.co.x *= 1.0 + skirt_flare * fl
                v.co.y += (0.018 + 0.08 * coat_whip) * fl
                v.co.z += rng.uniform(-0.008, 0.006) * fl
        bm.to_mesh(sh.data)
        bm.free()

        sh.data.materials.clear()
        sh.data.materials.append(mat)
        sol = sh.modifiers.new("Thickness", "SOLIDIFY")
        sol.thickness = thickness
        sol.offset = 1.0
        set_smooth(sh, True)
        return sh

    # 1. Fitted 1912 Open Ragged Vest / Short Jacket (shows shirt, bare forearms, fingers, and face!)
    make_rigged_shell(
        "VestJacket", coat_mat,
        zn_lo=0.47, zn_hi=0.77, ax_max=0.22,
        inflate_xy=0.006, thickness=0.005, fold_amp=0.003,
        skirt_flare=0.10, open_front=True,
    )

    # 2. Snug Leather Waist Belt
    make_rigged_shell(
        "WaistBelt", mats["child_belt"],
        zn_lo=0.49, zn_hi=0.525, ax_max=0.17,
        inflate_xy=0.009, thickness=0.006, fold_amp=0.001,
    )

    # 3. Boot Cuffs (subtle leather rim around lower shins/ankles)
    make_rigged_shell(
        "WorkBoots", mats["child_boots"],
        zn_lo=-0.01, zn_hi=0.12, ax_max=0.24,
        inflate_xy=0.005, thickness=0.005, fold_amp=0.0015,
    )

    # 4. Real 3D Glossy Eyeballs seated right in MPFB2 rest-pose eye.L / eye.R sockets (bound to "head"!)
    eye_l_pos = Vector(rig.data.bones["eye.L"].head_local) if (rig and "eye.L" in rig.data.bones) else Vector((0.026, -0.105, z_max - 0.09))
    eye_r_pos = Vector(rig.data.bones["eye.R"].head_local) if (rig and "eye.R" in rig.data.bones) else Vector((-0.026, -0.105, z_max - 0.09))
    head_center = (eye_l_pos + eye_r_pos) * 0.5 + Vector((0.0, 0.068, 0.022))

    bm_eyes = bmesh.new()
    for epos in (eye_l_pos, eye_r_pos):
        ret = bmesh.ops.create_uvsphere(bm_eyes, u_segments=14, v_segments=10, radius=0.0135)
        for v in ret["verts"]:
            v.co += epos + Vector((0.0, -0.004, 0.0))
    emesh = bpy.data.meshes.new(f"{human_mesh.name}_EyesMesh")
    bm_eyes.to_mesh(emesh)
    bm_eyes.free()
    eyes_obj = bpy.data.objects.new(f"{human_mesh.name}_Eyeballs", emesh)
    eyes_obj.data.materials.append(mats["child_eyes"])
    set_smooth(eyes_obj, True)
    link_obj(eyes_obj, col)
    _bind_object_to_bone_via_armature(eyes_obj, rig, "head")

    # 5. Anatomically Seated 1912 Newsboy Flat Cap OR Sculpted Scalp-Hugging Wind-Swept Hair!
    # Built in EXACT rest-pose character coords around `head_center` and bound to "head" via ARMATURE (ZERO floating!)
    if has_cap:
        bm_cap = bmesh.new()
        bmesh.ops.create_uvsphere(bm_cap, u_segments=24, v_segments=14, radius=1.0)
        for v in bm_cap.verts:
            if v.co.z < -0.18:
                v.co.z = -0.18
            # Authentic 1912 puffy 8-panel newsboy flat cap + forward stiff visor bill (-Y is face front!)
            v.co.x *= 0.098
            v.co.y *= 0.116
            v.co.z *= 0.062
            if v.co.y < -0.045 and v.co.z < 0.008:
                v.co.y -= 0.052  # Visor bill over brow
                v.co.z -= 0.010
            # Seat snugly on top of the child's skull!
            v.co += head_center + Vector((0.0, 0.004, 0.048))
        cmesh = bpy.data.meshes.new(f"{human_mesh.name}_CapMesh")
        bm_cap.to_mesh(cmesh)
        bm_cap.free()
        cap = bpy.data.objects.new(f"{human_mesh.name}_NewsboyCap", cmesh)
        cap.data.materials.append(cap_mat)
        set_smooth(cap, True)
        link_obj(cap, col)
        _bind_object_to_bone_via_armature(cap, rig, "head")
    else:
        # Sculpted scalp-hugging hair cap + natural wind-swept hair ribbons flowing BACK (+Y) & DOWN (-Z)!
        # Converted directly into a single rigged mesh bound to "head" -> ZERO floating spikes!
        bm_h = bmesh.new()
        # Base scalp hair volume hugging the crown & back of the skull
        ret_s = bmesh.ops.create_uvsphere(bm_h, u_segments=20, v_segments=12, radius=1.0)
        del_hf = []
        for v in ret_s["verts"]:
            x, y, z = v.co.x * 0.088, v.co.y * 0.098, v.co.z * 0.088
            # Pull back-hair slightly downward & windward (+Y)
            if y > 0.0:
                y += 0.022 * (1.0 + 0.5 * coat_whip)
                z -= 0.024 * (1.0 - max(0.0, z / 0.088))
            v.co = head_center + Vector((x, y, z + 0.012))
        for f in bm_h.faces:
            c = f.calc_center_median() - head_center
            # Carve out the entire face opening (-Y front below forehead!)
            if c.y < -0.022 and c.z < 0.046:
                del_hf.append(f)
            elif c.z < -0.055:
                del_hf.append(f)
        bmesh.ops.delete(bm_h, geom=del_hf, context="FACES")

        # Add 28 soft wind-blown layered hair locks rooted INSIDE the scalp and curving gracefully back (+Y/-Z)!
        rng_h = random.Random(900 + idx)
        for s in range(28):
            theta = rng_h.uniform(-0.25 * math.pi, 1.25 * math.pi)  # Sides, crown & back (+Y hemisphere)
            phi = rng_h.uniform(0.15, 0.55 * math.pi)
            root_off = Vector((
                0.082 * math.sin(phi) * math.cos(theta),
                0.090 * math.sin(phi) * math.sin(theta),
                0.015 + 0.082 * math.cos(phi),
            ))
            p0 = head_center + root_off
            # Flow backward (+Y) and gently downward (-Z) with wind — NEVER straight up!
            flow = Vector((
                root_off.x * 0.35 + rng_h.uniform(-0.02, 0.02),
                0.075 + 0.055 * coat_whip + rng_h.uniform(-0.015, 0.025),
                -0.055 + 0.018 * coat_whip + rng_h.uniform(-0.015, 0.012),
            ))
            pts = [
                p0,
                p0 + flow * 0.35 + Vector((0, 0, 0.008)),
                p0 + flow * 0.72 + Vector((0, 0, -0.006)),
                p0 + flow * 1.05 + Vector((0, 0, -0.018)),
            ]
            w_rad = [0.016, 0.014, 0.009, 0.002]
            prev_ring = None
            for k, (pt, rad) in enumerate(zip(pts, w_rad)):
                tang = (pts[min(k + 1, 3)] - pts[max(k - 1, 0)]).normalized()
                u_ax = tang.cross(Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))).normalized()
                v_ax = tang.cross(u_ax).normalized()
                ring = [bm_h.verts.new(pt + (u_ax * math.cos(a) * rad + v_ax * math.sin(a) * rad * 0.55)) for a in (0.0, 1.57, 3.14, 4.71)]
                if prev_ring:
                    for side_i in range(4):
                        s2 = (side_i + 1) % 4
                        bm_h.faces.new((prev_ring[side_i], prev_ring[s2], ring[s2], ring[side_i]))
                prev_ring = ring

        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
        hmesh = bpy.data.meshes.new(f"{human_mesh.name}_HairMesh")
        bm_h.to_mesh(hmesh)
        bm_h.free()
        hair_obj = bpy.data.objects.new(f"{human_mesh.name}_Hair", hmesh)
        hair_obj.data.materials.append(hair_mat)
        set_smooth(hair_obj, True)
        link_obj(hair_obj, col)
        _bind_object_to_bone_via_armature(hair_obj, rig, "head")


def _aim_bone_world(rig, bname: str, target_world_dir, blend: float = 1.0):
    """Align a pose bone's local +Y axis along `target_world_dir` cleanly in 3D world space."""
    pb = rig.pose.bones.get(bname)
    if not pb:
        return
    bpy.context.view_layer.update()
    cur_mat = rig.matrix_world @ pb.matrix
    cur_y = (cur_mat.to_3x3() @ Vector((0, 1, 0))).normalized()
    tgt = Vector(target_world_dir).normalized()
    rot_w = Quaternion(Vector((1, 0, 0)), math.pi) if cur_y.dot(tgt) < -0.999 else cur_y.rotation_difference(tgt)
    new_world_rot = rot_w.to_matrix() @ cur_mat.to_3x3()
    par_w = (rig.matrix_world @ pb.parent.matrix).to_3x3() if pb.parent else rig.matrix_world.to_3x3()
    rest_rel = (
        (pb.bone.parent.matrix_local.to_3x3().inverted() @ pb.bone.matrix_local.to_3x3())
        if pb.bone.parent
        else pb.bone.matrix_local.to_3x3()
    )
    basis = rest_rel.inverted() @ par_w.inverted() @ new_world_rot
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = pb.rotation_quaternion.slerp(basis.to_quaternion(), blend)
    bpy.context.view_layer.update()


# Verified world-space limb/spine vector targets applied AFTER root loc/rot/scale!
VECTOR_POSES = {
    "sprint": {
        "spine02": (0.52, -0.10, 0.84),
        "spine01": (0.62, -0.10, 0.78),
        "head": (0.48, -0.25, 0.82),
        "upperarm01.L": (0.55, 0.15, -0.78),
        "lowerarm01.L": (0.92, -0.10, 0.35),
        "upperarm01.R": (-0.65, -0.15, -0.72),
        "lowerarm01.R": (0.45, -0.20, -0.86),
        "upperleg01.L": (0.72, -0.10, -0.68),
        "lowerleg01.L": (0.12, 0.05, -0.98),
        "upperleg01.R": (-0.68, 0.10, -0.72),
        "lowerleg01.R": (-0.88, 0.10, -0.45),
    },
    "hero_leap": {
        "head": (0.85, -0.15, 0.45),
        "upperarm01.R": (0.90, 0.24, -0.35),
        "lowerarm01.R": (0.92, 0.22, -0.32),
        "upperarm01.L": (-0.75, 0.25, -0.45),
        "lowerarm01.L": (-0.85, 0.15, -0.25),
        "upperleg01.R": (-0.88, 0.10, -0.42),
        "lowerleg01.R": (-0.94, 0.15, -0.15),
        "upperleg01.L": (-0.52, -0.35, -0.78),
        "lowerleg01.L": (-0.86, 0.05, -0.35),
    },
    "hero_rescuer": {
        "spine02": (-0.65, -0.15, 0.72),
        "spine01": (-0.72, -0.15, 0.65),
        "head": (-0.85, -0.15, 0.35),
        "upperarm01.L": (-0.52, -0.55, 0.65),
        "lowerarm01.L": (-0.48, -0.58, 0.66),
        "upperarm01.R": (0.48, -0.25, -0.84),
        "lowerarm01.R": (0.35, -0.35, -0.86),
        "upperleg01.L": (-0.62, -0.32, -0.72),
        "lowerleg01.L": (0.78, 0.12, -0.60),
        "upperleg01.R": (-0.42, 0.28, -0.86),
        "lowerleg01.R": (0.82, 0.18, -0.54),
    },
    "sky_rider_joy": {
        "upperarm01.L": (-0.45, -0.15, 0.88),
        "lowerarm01.L": (-0.35, -0.15, 0.92),
        "upperarm01.R": (0.45, -0.15, 0.88),
        "lowerarm01.R": (0.35, -0.15, 0.92),
        "upperleg01.L": (-0.42, -0.65, -0.62),
        "lowerleg01.L": (0.35, 0.25, -0.90),
        "upperleg01.R": (0.42, -0.65, -0.62),
        "lowerleg01.R": (-0.35, 0.25, -0.90),
    },
    "cliff_climb": {
        "upperarm01.L": (-0.28, 0.15, 0.94),
        "lowerarm01.L": (-0.18, 0.25, 0.95),
        "upperarm01.R": (0.24, 0.18, 0.95),
        "lowerarm01.R": (0.12, 0.30, 0.94),
        "upperleg01.L": (-0.42, 0.55, -0.72),
        "lowerleg01.L": (0.10, -0.15, -0.98),
        "upperleg01.R": (0.38, 0.45, -0.80),
        "lowerleg01.R": (-0.10, -0.10, -0.99),
    },
    "tumble_fall": {
        "upperarm01.L": (-0.75, -0.25, 0.60),
        "lowerarm01.L": (-0.82, -0.15, 0.55),
        "upperarm01.R": (0.72, -0.25, 0.64),
        "lowerarm01.R": (0.85, -0.10, 0.52),
        "upperleg01.L": (-0.52, -0.45, -0.72),
        "lowerleg01.L": (-0.35, 0.15, -0.92),
        "upperleg01.R": (0.48, -0.40, -0.78),
        "lowerleg01.R": (0.65, 0.15, -0.74),
    },
    "impaled_slump": {
        # Upright-tilted 3/4 tragic hanging pose facing camera-right: head droops onto chest,
        # BOTH arms & BOTH legs dangle helplessly straight down under gravity!
        "spine02": (0.20, -0.10, 0.96),
        "spine01": (0.12, -0.12, 0.98),
        "neck02": (0.26, -0.30, -0.45),
        "head": (0.24, -0.35, -0.62),
        "upperarm01.L": (0.20, -0.08, -0.97),
        "lowerarm01.L": (0.08, -0.14, -0.98),
        "upperarm01.R": (-0.18, -0.08, -0.98),
        "lowerarm01.R": (-0.06, -0.14, -0.98),
        "upperleg01.L": (0.06, 0.12, -0.99),
        "lowerleg01.L": (-0.04, 0.28, -0.95),
        "upperleg01.R": (-0.08, 0.08, -0.99),
        "lowerleg01.R": (0.02, 0.24, -0.97),
    },
}


def _seat_rig_pelvis(rig, target_world):
    """Shift a posed child rig so its hip/root bone lands exactly on target_world."""
    if not rig:
        return
    rb = rig.pose.bones.get("root")
    if not rb:
        return
    bpy.context.view_layer.update()
    cur = rig.matrix_world @ rb.head
    rig.location += Vector(target_world) - cur
    bpy.context.view_layer.update()


def _clasp_hero_hands(jumper_rig, rescuer_rig):
    """Aim both reaching arms at one shared catch point so the rescue reads as a real hand-clasp."""
    if not jumper_rig or not rescuer_rig:
        return
    bpy.context.view_layer.update()
    jb = jumper_rig.pose.bones.get("wrist.R")
    rb = rescuer_rig.pose.bones.get("wrist.L")
    if not jb or not rb:
        return
    jw = jumper_rig.matrix_world @ jb.head
    rw = rescuer_rig.matrix_world @ rb.head
    catch = (jw + rw) * 0.5
    for rig, side in ((jumper_rig, "R"), (rescuer_rig, "L")):
        for bn in (f"upperarm01.{side}", f"lowerarm01.{side}"):
            pb = rig.pose.bones.get(bn)
            if not pb:
                continue
            head = rig.matrix_world @ pb.head
            _aim_bone_world(rig, bn, catch - head, blend=0.96)
    bpy.context.view_layer.update()


def _pose_mpfb_rig(rig, bone_eulers_deg: dict, finger_mode: str = "natural", pose_key: str = ""):
    """Apply local Euler accents + 3D world-space vector limb aiming + finger curl/splay."""
    if not rig:
        return
    for bname, deg_xyz in bone_eulers_deg.items():
        pb = rig.pose.bones.get(bname)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = tuple(math.radians(a) for a in deg_xyz)

    # Finger articulation (positive +X curls inward toward palm; negative -X splays open)
    for side in ("L", "R"):
        sgn = 1.0 if side == "L" else -1.0
        for f_idx in range(1, 6):
            for seg in (1, 2, 3):
                pb = rig.pose.bones.get(f"finger{f_idx}-{seg}.{side}")
                if not pb:
                    continue
                pb.rotation_mode = "XYZ"
                if finger_mode == "splay":
                    spread = (f_idx - 3) * 6.5 * sgn if seg == 1 else 0.0
                    pb.rotation_euler = (math.radians(-8.0), 0.0, math.radians(spread))
                elif finger_mode == "grip":
                    pb.rotation_euler = (math.radians(48.0 if seg > 1 else 36.0), 0.0, 0.0)
                elif finger_mode == "limp":
                    pb.rotation_euler = (math.radians(16.0 + f_idx * 3.0), 0.0, math.radians((f_idx - 3) * 2.5 * sgn))
                else:
                    pb.rotation_euler = (math.radians(22.0 + f_idx * 2.0), 0.0, 0.0)
    bpy.context.view_layer.update()
    if pose_key in VECTOR_POSES:
        for bn, vec in VECTOR_POSES[pose_key].items():
            _aim_bone_world(rig, bn, vec)


# Dynamic cinema-grade bone pose presets for MPFB2 default rig (facing -Y, Z up, +X left, -X right)
POSE_PRESETS = {
    "sprint": {
        "spine03": (22, 0, -8),
        "spine02": (18, 0, -6),
        "head": (-24, 0, 10),
        "jaw": (10, 0, 0),
        "upperarm01.R": (-62, 12, -42),
        "lowerarm01.R": (78, 0, 0),
        "upperarm01.L": (54, -12, 44),
        "lowerarm01.L": (68, 0, 0),
        "upperleg01.R": (-64, 0, 0),
        "lowerleg01.R": (74, 0, 0),
        "upperleg01.L": (52, 0, 0),
        "lowerleg01.L": (46, 0, 0),
    },
    "hero_leap": {
        # Dynamic mid-air dive of faith! Torso arched forward, right arm & fingers splayed toward rescuer!
        "spine03": (-20, 0, 12),
        "spine02": (-16, 0, 14),
        "spine01": (-12, 0, 10),
        "neck02": (-22, 0, -14),
        "head": (-16, 0, -16),
        "jaw": (14, 0, 0),
        "clavicle.R": (0, 0, -26),
        "upperarm01.R": (-126, 12, -30),
        "lowerarm01.R": (8, 0, 0),
        "clavicle.L": (0, 0, 18),
        "upperarm01.L": (56, -24, 58),
        "lowerarm01.L": (34, 0, 0),
        "upperleg01.R": (42, 0, -10),
        "lowerleg01.R": (54, 0, 0),
        "upperleg01.L": (22, 0, 12),
        "lowerleg01.L": (68, 0, 0),
    },
    "hero_rescuer": {
        # Kneeling/bracing astride banking paper plane: left arm stretched left to catch jumper, right hand bracing on wing!
        "spine03": (24, -18, 16),
        "spine02": (22, -16, 14),
        "neck02": (-16, 8, -10),
        "head": (-24, 12, -16),
        "jaw": (12, 0, 0),
        "clavicle.L": (0, 0, 26),
        "upperarm01.L": (-118, -18, 42),
        "lowerarm01.L": (8, 0, 0),
        "upperarm01.R": (42, -18, -32),
        "lowerarm01.R": (58, 0, 0),
        "upperleg01.L": (-76, 0, 20),
        "lowerleg01.L": (98, 0, 0),
        "upperleg01.R": (-62, 0, -24),
        "lowerleg01.R": (92, 0, 0),
    },
    "sky_rider_joy": {
        # Riding flying open book / paper plane, arms flung high & wide in triumph!
        "spine03": (-14, 0, 6),
        "spine02": (-14, 0, 4),
        "head": (-26, 0, -6),
        "jaw": (10, 0, 0),
        "upperarm01.L": (-142, -20, 44),
        "lowerarm01.L": (14, 0, 0),
        "upperarm01.R": (-138, 20, -46),
        "lowerarm01.R": (16, 0, 0),
        "upperleg01.L": (-52, 0, 24),
        "lowerleg01.L": (68, 0, 0),
        "upperleg01.R": (-46, 0, -24),
        "lowerleg01.R": (62, 0, 0),
    },
    "cliff_climb": {
        # Desperately clinging to sheer vertical rock face, reaching up for crevices!
        "spine03": (14, 0, 4),
        "spine02": (10, 0, 0),
        "head": (-38, 0, 8),
        "jaw": (8, 0, 0),
        "upperarm01.L": (-145, -10, 26),
        "lowerarm01.L": (46, 0, 0),
        "upperarm01.R": (-120, 10, -34),
        "lowerarm01.R": (68, 0, 0),
        "upperleg01.L": (-66, 0, 20),
        "lowerleg01.L": (82, 0, 0),
        "upperleg01.R": (-28, 0, -16),
        "lowerleg01.R": (42, 0, 0),
    },
    "tumble_fall": {
        # Losing grip and flailing helplessly backward into the burning chasm
        "spine03": (-32, 16, 18),
        "spine02": (-26, -14, 12),
        "head": (28, 12, 22),
        "jaw": (20, 0, 0),
        "upperarm01.L": (-118, -28, 68),
        "lowerarm01.L": (28, 0, 0),
        "upperarm01.R": (-96, 26, -74),
        "lowerarm01.R": (42, 0, 0),
        "upperleg01.L": (-48, 0, 24),
        "lowerleg01.L": (58, 0, 0),
        "upperleg01.R": (32, 0, -22),
        "lowerleg01.R": (36, 0, 0),
    },
    "heap_rest": {
        # Supine rest in the mass grave: arms settled beside the torso, legs slightly bent.
        "spine03": (8, 6, 5),
        "spine02": (6, 5, 3),
        "head": (12, 16, -12),
        "jaw": (8, 0, 0),
        "upperarm01.L": (-16, -10, 20),
        "lowerarm01.L": (32, 0, 0),
        "upperarm01.R": (10, 10, -16),
        "lowerarm01.R": (28, 0, 0),
        "upperleg01.L": (-14, 0, 9),
        "lowerleg01.L": (22, 0, 0),
        "upperleg01.R": (-8, 0, -7),
        "lowerleg01.R": (18, 0, 0),
    },
    "fallen_abyss": {
        # Motionless crumpled figure in pit dust/ash
        "spine03": (24, 18, 14),
        "spine02": (20, 14, 10),
        "head": (28, 22, -20),
        "jaw": (12, 0, 0),
        "upperarm01.L": (-42, -24, 72),
        "lowerarm01.L": (56, 0, 0),
        "upperarm01.R": (38, 20, -62),
        "lowerarm01.R": (48, 0, 0),
        "upperleg01.L": (-38, 0, 18),
        "lowerleg01.L": (48, 0, 0),
        "upperleg01.R": (-16, 0, -16),
        "lowerleg01.R": (24, 0, 0),
    },
    "impaled_slump": {
        # Arch-backed lifeless silhouette impaled through chest on the foreground steel spear:
        # Chest arched over spike, head fallen slack sideways, mouth slack, arms & legs hanging dead downward!
        "spine03": (-22, 0, 0),
        "spine02": (-24, 0, 0),
        "spine01": (-18, 0, 0),
        "neck02": (28, 14, 10),
        "head": (36, 18, 12),
        "jaw": (18, 0, 0),
        "clavicle.L": (0, 0, -18),
        "upperarm01.L": (-72, -16, -24),
        "lowerarm01.L": (24, 0, 0),
        "clavicle.R": (0, 0, 18),
        "upperarm01.R": (-68, 16, 26),
        "lowerarm01.R": (28, 0, 0),
        "upperleg01.L": (-26, 0, 8),
        "lowerleg01.L": (38, 0, 0),
        "upperleg01.R": (-18, 0, -8),
        "lowerleg01.R": (46, 0, 0),
    },
}


def _load_base_child_template():
    """
    Append the approved untextured local MPFB2 BaseChild_Rig + BaseChild_MPFB from
    base_child_local.blend and bake its macro shape keys cleanly into rest vertices
    so every child instance shares the exact 19,158-vert human mesh and 163-bone rig.
    """
    if not BASE_CHILD_BLEND.exists():
        print(f"WARN: {BASE_CHILD_BLEND} not found; falling back to MPFB2 API.")
        return None, None
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(str(BASE_CHILD_BLEND), link=False) as (df, dt):
        wanted = [n for n in ("BaseChild_Rig", "BaseChild_MPFB") if n in df.objects]
        dt.objects = wanted
    loaded = [o for o in bpy.data.objects if o not in before]
    rig = next((o for o in loaded if o.type == "ARMATURE"), None)
    mesh = next((o for o in loaded if o.type == "MESH"), None)
    if not rig or not mesh:
        return None, None

    # Temporarily link to scene collection to bake shape keys cleanly into child proportions (z=0..1.268m)
    scene_col = bpy.context.scene.collection
    if mesh.name not in scene_col.objects:
        scene_col.objects.link(mesh)
    if rig.name not in scene_col.objects:
        scene_col.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    if mesh.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    mesh.data.materials.clear()
    set_smooth(mesh, True)
    scene_col.objects.unlink(mesh)
    scene_col.objects.unlink(rig)
    return rig, mesh


def _build_impaled_wound_and_blood(impaled_rig, impaled_mesh, chest_entry, chest_exit, spike_dir, mats, col):
    """
    Build visceral 3D blood entry/exit collars around the piercing steel blade, dripping blood
    strands off the child's dangling hands/coat, and stain the torso polygons around the wound!
    """
    rng = random.Random(191299)
    # 1. Assign crimson blood material onto chest/back polygons right around the impalement site
    blood_slot_idx = len(impaled_mesh.data.materials)
    impaled_mesh.data.materials.append(mats["blood_stain"])
    inv_m = impaled_mesh.matrix_world.inverted()
    local_entry = inv_m @ chest_entry
    local_exit = inv_m @ chest_exit
    for poly in impaled_mesh.data.polygons:
        c = poly.center
        # Note: poly.center is in rest-pose coords; compare against spine02 rest head/center
        if (c - Vector((0.0, 0.01, 0.87))).length < 0.14:
            poly.material_index = blood_slot_idx

    # 2. 3D organic blood wound collars (entry chest + exit upper back) + dripping blood streams
    bm = bmesh.new()
    for center, r_base in ((chest_entry, 0.088), (chest_exit, 0.068)):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r_base)
        for v in ret["verts"]:
            n_dir = v.co.normalized()
            jag = 1.0 + 0.35 * math.sin(v.co.x * 45.0 + v.co.y * 38.0) + rng.uniform(-0.18, 0.22)
            v.co = center + n_dir * (r_base * jag)
            # Flatten slightly perpendicular to spike_dir so it hugs chest/back around the spear
            v.co -= spike_dir * (v.co - center).dot(spike_dir) * 0.45

    # Hanging blood drips falling downward in gravity from chest wound & exit wound
    for origin in (chest_entry, chest_exit):
        for di in range(4):
            off = Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.04, 0.04), -0.02))
            p0 = origin + off
            length = rng.uniform(0.18, 0.48)
            segs = 6
            prev_ring = None
            for k in range(segs):
                u = k / (segs - 1)
                p = p0 + Vector((0.0, 0.0, -u * length))
                rad = 0.012 * (1.0 - 0.5 * u) + (0.008 if k == segs - 1 else 0.0)
                ring = [bm.verts.new(p + Vector((math.cos(a) * rad, math.sin(a) * rad, 0.0))) for a in (0.0, 1.57, 3.14, 4.71)]
                if prev_ring:
                    for s_i in range(4):
                        s2 = (s_i + 1) % 4
                        bm.faces.new((prev_ring[s_i], prev_ring[s2], ring[s2], ring[s_i]))
                prev_ring = ring
            ret_d = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.014)
            for v in ret_d["verts"]:
                v.co.z *= 1.5
                v.co += p0 + Vector((0.0, 0.0, -length - 0.02))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    w_mesh = bpy.data.meshes.new("Child_ImpaledBloodWound_Mesh")
    bm.to_mesh(w_mesh)
    bm.free()
    w_obj = bpy.data.objects.new("Child_ImpaledBloodWound", w_mesh)
    w_obj.data.materials.append(mats["blood_stain"])
    set_smooth(w_obj, True)
    link_obj(w_obj, col)
    return w_obj


def build_all_child_workers(col_children, mats, sky_rider_anchors):
    """
    Generate all child workers from the exact approved local MPFB2 base mesh
    (base_child_local.blend, 19,158 verts, 163-bone rig) across all 5 action groups!
    """
    tpl_rig, tpl_mesh = _load_base_child_template()
    mpfb_api = None if tpl_rig else _enable_mpfb2()

    def spawn_child(name, loc, rot_deg, pose_key, scale=1.0, age_val=0.16, gender_val=0.8, has_cap=True, coat_whip=0.0, idx=0, finger_mode="natural", use_subsurf=True):
        if tpl_rig and tpl_mesh:
            rig = tpl_rig.copy()
            rig.data = tpl_rig.data
            rig.name = f"{name}_Rig"
            h = tpl_mesh.copy()
            h.data = tpl_mesh.data.copy()
            h.name = name
            h.parent = rig
            for m in h.modifiers:
                if m.type == "ARMATURE":
                    m.object = rig
            if use_subsurf:
                sub = h.modifiers.new("SmoothSubdiv", "SUBSURF")
                sub.levels = 0
                sub.render_levels = 1
            link_obj(rig, col_children)
            link_obj(h, col_children)
            _add_child_garments_to_rig(h, rig, idx, mats, col_children, has_cap=has_cap, coat_whip=coat_whip)
            rig.location = loc
            rig.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            rig.scale = (scale, scale, scale)
            bpy.context.view_layer.update()
            _pose_mpfb_rig(rig, POSE_PRESETS[pose_key], finger_mode=finger_mode, pose_key=pose_key)
            return rig, h
        elif mpfb_api:
            HumanService, TargetService, HumanObjectProperties = mpfb_api
            h = HumanService.create_human()
            h.name = name
            HumanObjectProperties.set_value("age", 0.16, entity_reference=h)
            HumanObjectProperties.set_value("gender", 0.8, entity_reference=h)
            HumanObjectProperties.set_value("weight", 0.36, entity_reference=h)
            HumanObjectProperties.set_value("muscle", 0.22, entity_reference=h)
            TargetService.reapply_macro_details(h)
            rig = HumanService.add_builtin_rig(h, "default", import_weights=True)
            rig.name = f"{name}_Rig"
            link_obj(rig, col_children)
            link_obj(h, col_children)
            _add_child_garments_to_rig(h, rig, idx, mats, col_children, has_cap=has_cap, coat_whip=coat_whip)
            rig.location = loc
            rig.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            rig.scale = (scale, scale, scale)
            bpy.context.view_layer.update()
            _pose_mpfb_rig(rig, POSE_PRESETS[pose_key], finger_mode=finger_mode, pose_key=pose_key)
            return rig, h
        else:
            h = _append_hbm_object("GEO-body_male_realistic", name, col_children)
            recenter_mesh_to_origin(h, z_bottom=True)
            h.scale = (0.72 * scale, 0.72 * scale, 0.72 * scale)
            h.location = loc
            h.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            _add_child_garments_to_rig(h, None, idx, mats, col_children, has_cap=has_cap, coat_whip=coat_whip)
            return h, h

    children = {}
    c_idx = 0

    # GROUP 1: Cliff Runners (3 kids sprinting along left cliff edge past Capitalist's boots toward cliff lip!)
    runners_spec = [
        ("Child_CliffRunner_01", (-1.45, -0.45, 5.12), (0, 0, 82), 1.12, 0.17, 0.9, True),
        ("Child_CliffRunner_02", (-2.35, -0.70, 5.16), (0, 0, 76), 1.04, 0.14, 0.2, False),
        ("Child_CliffRunner_03", (-3.85, -0.45, 5.20), (0, 0, 88), 1.06, 0.19, 0.85, True),
    ]
    for nm, loc, rot, sc, age, gen, cap in runners_spec:
        spawn_child(nm, loc, rot, "sprint", sc, age, gen, has_cap=cap, coat_whip=0.6, idx=c_idx, finger_mode="splay")
        c_idx += 1

    # GROUP 2: THE HERO JUMPER (Cleanly mid-air over the chasm, reaching right across open golden gap!)
    jumper_rig, jumper_mesh = spawn_child(
        "Child_HERO_JUMPER",
        HERO_JUMPER_POS,
        rot_deg=(52.0, -12.0, 90.0),
        pose_key="hero_leap",
        scale=1.26,
        age_val=0.17,
        gender_val=0.85,
        has_cap=False,
        coat_whip=1.5,
        idx=c_idx,
        finger_mode="splay",
    )
    children["hero_jumper"] = (jumper_rig, jumper_mesh)
    c_idx += 1

    # GROUP 3: THE HERO RESCUER ON PAPER AIRPLANE (Knees resting flush on banking wing, right hand bracing, left hand reaching!)
    rescuer_rig, rescuer_mesh = spawn_child(
        "Child_HERO_RESCUER",
        HERO_RESCUER_POS,
        rot_deg=(22.0, -16.0, -88.0),
        pose_key="hero_rescuer",
        scale=1.26,
        age_val=0.18,
        gender_val=0.15,
        has_cap=False,
        coat_whip=1.2,
        idx=c_idx,
        finger_mode="splay",
    )
    # Lock the kneeling hips onto the left wing so the rescuer never floats above the paper.
    _seat_rig_pelvis(rescuer_rig, HERO_RESCUER_POS)
    children["hero_rescuer"] = (rescuer_rig, rescuer_mesh)
    _clasp_hero_hands(jumper_rig, rescuer_rig)
    c_idx += 1

    # GROUP 4: THE SKY ASCENSION RIDERS (6 kids seated cleanly on open books & squadron paper airplanes!)
    for i, anchor in enumerate(sky_rider_anchors):
        loc = anchor["seat_world"]
        rot = anchor["rider_rot_deg"]
        sc = anchor["rider_scale"]
        rig, mesh = spawn_child(
            f"Child_SkyRider_{i + 1:02d}",
            loc,
            rot,
            "sky_rider_joy",
            scale=sc,
            age_val=0.14 + 0.015 * (i % 4),
            gender_val=0.85 if i % 2 == 0 else 0.15,
            has_cap=(i % 3 == 0),
            coat_whip=1.4,
            idx=c_idx,
            finger_mode="splay",
        )
        # Plant the hips on the book gutter / plane keel instead of letting the child hover.
        _seat_rig_pelvis(rig, loc + Vector((0.0, 0.0, 0.055 * sc)))
        c_idx += 1

    # GROUP 5A: Cliff Face Climbers (4 children clinging desperately to rock_face_01 / rock_face_02!)
    climbers_spec = [
        ("Child_CliffClimber_01", (-1.18, -0.42, 3.35), (8, -6, -86), 0.98, 0.15, 0.85, True),
        ("Child_CliffClimber_02", (-1.32, -0.68, 2.05), (10, 4, -80), 0.96, 0.16, 0.15, False),
        ("Child_CliffClimber_03", (-1.05, -0.92, 0.95), (6, -8, -72), 1.00, 0.18, 0.90, True),
        ("Child_CliffClimber_04", (-1.75, -1.15, 2.75), (12, 6, -58), 0.94, 0.14, 0.25, False),
    ]
    for nm, loc, rot, sc, age, gen, cap in climbers_spec:
        spawn_child(nm, loc, rot, "cliff_climb", sc, age, gen, has_cap=cap, coat_whip=0.2, idx=c_idx, finger_mode="grip")
        c_idx += 1

    # GROUP 5B: Tumbling Mid-Fall Victims (2 children losing grip & falling backward into explosion-lit pit!)
    tumblers_spec = [
        ("Child_Tumbling_01", (-0.15, -0.58, 2.75), (-52, 28, 38), 1.04, 0.16, 0.80, False),
        ("Child_Tumbling_02", (0.65, -0.45, 1.55), (125, -35, -24), 1.00, 0.15, 0.20, True),
    ]
    for nm, loc, rot, sc, age, gen, cap in tumblers_spec:
        spawn_child(nm, loc, rot, "tumble_fall", sc, age, gen, has_cap=cap, coat_whip=1.0, idx=c_idx, finger_mode="splay")
        c_idx += 1

    # GROUP 5C: MASSIVE FOREGROUND MOUNTAIN OF DEAD CHILDREN (34 tangled richly dressed/bloodied bodies in foreground pit!)
    rng_pit = random.Random(191255)
    def _heap_surface_z(hx, hy):
        hu = (hx - 1.45) / 2.35
        hw = (hy + 1.10) / 2.05
        return -0.35 + math.exp(-(hu * hu * 1.05 + hw * hw * 1.15)) * 2.50 + 0.12 * math.sin(hx * 3.1 + hy * 2.7)

    # Generate 34 bodies draped in overlapping contour rings down the foreground heap,
    # each one lying along the slope (heads/feet follow the surface) instead of floating in a random jumble.
    heap_cx, heap_cy = 1.45, -1.10
    pit_corpse_specs = []
    ring_specs = [
        (0.46, 6, 0.98, 1.06),
        (0.80, 10, 1.00, 1.08),
        (1.14, 13, 1.02, 1.10),
        (1.48, 14, 1.00, 1.12),
        (1.82, 12, 0.98, 1.10),
    ]
    for ri, (rad, count, smin, smax) in enumerate(ring_specs):
        for k in range(count):
            theta = (k + 0.5 * (ri % 2)) * (2.0 * math.pi / count) + rng_pit.uniform(-0.12, 0.12)
            r = rad + rng_pit.uniform(-0.12, 0.12)
            cx = heap_cx + math.cos(theta) * r
            cy = heap_cy + math.sin(theta) * r
            # Lie along the contour, alternating head direction, with a little organic skew.
            tangent = theta + (math.pi if (k + ri) % 2 else 0.0) + rng_pit.uniform(-0.30, 0.30)
            hx, hy = -math.sin(tangent), math.cos(tangent)
            sc = rng_pit.uniform(smin, smax)
            half_len = 0.64 * sc
            fx, fy = cx - hx * half_len, cy - hy * half_len
            z_feet = _heap_surface_z(fx, fy)
            z_head = _heap_surface_z(fx + hx * 2.0 * half_len, fy + hy * 2.0 * half_len)
            slope = math.degrees(math.atan2(z_head - z_feet, 2.0 * half_len))
            loc = (fx, fy, z_feet + 0.12 + rng_pit.uniform(-0.02, 0.04))
            rot = (
                -90.0 + slope + rng_pit.uniform(-7.0, 7.0),
                rng_pit.uniform(-12.0, 12.0),
                math.degrees(tangent),
            )
            pose = "heap_rest" if (k + ri) % 3 else "fallen_abyss"
            pit_corpse_specs.append((loc, rot, sc, pose))
    # Four bodies slumped over the summit, breaking the ring pattern.
    for k in range(4):
        ang = rng_pit.uniform(0.0, 2.0 * math.pi)
        r = rng_pit.uniform(0.10, 0.28)
        cx = heap_cx + math.cos(ang) * r
        cy = heap_cy + math.sin(ang) * r
        sc = rng_pit.uniform(1.00, 1.08)
        loc = (cx, cy, _heap_surface_z(cx, cy) + 0.12)
        rot = (
            -90.0 + rng_pit.uniform(-14.0, 14.0),
            rng_pit.uniform(-18.0, 18.0),
            rng_pit.uniform(-180.0, 180.0),
        )
        pit_corpse_specs.append((loc, rot, sc, "fallen_abyss"))

    for ci, (loc, rot, sc, p_key) in enumerate(pit_corpse_specs):
        c_rig, c_mesh = spawn_child(
            f"Child_PitCorpse_{ci + 1:02d}",
            loc,
            rot,
            p_key,
            scale=sc,
            age_val=0.14 + 0.01 * (ci % 4),
            gender_val=0.85 if ci % 2 == 0 else 0.15,
            has_cap=(ci % 4 == 0),
            coat_whip=0.0,
            idx=c_idx,
            finger_mode="limp",
            use_subsurf=False,
        )
        # Stain torso/limbs on several corpses with dried blood for stark realism
        if ci % 2 == 0 and c_mesh and c_mesh.data.polygons:
            bs_i = len(c_mesh.data.materials)
            c_mesh.data.materials.append(mats["blood_stain"])
            for p in c_mesh.data.polygons:
                if (p.center - Vector((rng_pit.uniform(-0.10, 0.10), 0.0, rng_pit.uniform(0.45, 1.00)))).length < 0.22:
                    p.material_index = bs_i
        c_idx += 1

    # GROUP 5D: FOREGROUND SHOCK BEAT — Lifeless Child Impaled Cleanly Through Chest on Sleek Steel Spear!
    # Facing 3/4 front-right toward camera (-Y rotated -40° Z, slightly leaning back) so chest, head, arms & legs read clearly!
    imp_rig, imp_mesh = spawn_child(
        "Child_FG_ImpaledSilhouette",
        FG_SPIKE_TIP,
        rot_deg=(-18.0, 22.0, -40.0),
        pose_key="impaled_slump",
        scale=1.02,
        age_val=0.15,
        gender_val=0.85,
        has_cap=False,
        coat_whip=0.05,
        idx=c_idx,
        finger_mode="limp",
    )
    bpy.context.view_layer.update()
    spike_dir = (FG_SPIKE_TIP - FG_SPIKE_BASE).normalized()
    chest_target = FG_SPIKE_TIP - spike_dir * 0.56  # 56cm sleek steel lance blade punches visibly OUT the back!
    if imp_rig.type == "ARMATURE" and "spine02" in imp_rig.pose.bones:
        chest_now = imp_rig.matrix_world @ imp_rig.pose.bones["spine02"].center
        imp_rig.location += (chest_target - chest_now)
        bpy.context.view_layer.update()
    _build_impaled_wound_and_blood(
        imp_rig,
        imp_mesh,
        chest_entry=chest_target - spike_dir * 0.09,
        chest_exit=chest_target + spike_dir * 0.10,
        spike_dir=spike_dir,
        mats=mats,
        col=col_children,
    )
    # Extra crimson blood drips hanging straight down from the exiting spearhead tip!
    bm_tip = bmesh.new()
    for di in range(3):
        p_tip = FG_SPIKE_TIP - spike_dir * (0.04 + di * 0.09)
        ret = bmesh.ops.create_icosphere(bm_tip, subdivisions=2, radius=0.016)
        for v in ret["verts"]:
            v.co.z = v.co.z * 2.4 - 0.03
            v.co += p_tip
    tip_m = bpy.data.meshes.new("FG_SpearTipBloodDrops_Mesh")
    bm_tip.to_mesh(tip_m)
    bm_tip.free()
    tip_o = bpy.data.objects.new("FG_SpearTipBloodDrops", tip_m)
    tip_o.data.materials.append(mats["blood_stain"])
    set_smooth(tip_o, True)
    link_obj(tip_o, col_children)
    children["impaled"] = (imp_rig, imp_mesh)
    c_idx += 1

    # Remove unused template objects
    if tpl_mesh and tpl_mesh.name in bpy.data.objects:
        bpy.data.objects.remove(tpl_mesh, do_unlink=True)
    if tpl_rig and tpl_rig.name in bpy.data.objects:
        bpy.data.objects.remove(tpl_rig, do_unlink=True)

    print(f"Spawned {c_idx} anatomically accurate local-base child workers across all 5 action groups!")
    return children


# ==============================================================================
# SECTION 5 — VEHICLES OF ESCAPE (GIANT PAPER PLANES, OPEN BOOKS & TRAILING PAGES)
# ==============================================================================

def _create_folded_paper_airplane(name, length, wingspan, mat, col, camber_deg=14.0):
    """
    Authentic razor-sharp folded dart/glider paper airplane:
    - Subdivided fold topology with Edge Crease = 1.0 along central fuselage keel & wing creases
    - Solidify = 0.0025 m (crisp visible layered paper thickness!)
    - Subtle aerodynamic wing camber via Simple Deform (Bend) + slightly curled trailing edges
    - Clean 0..1 UVs so 1909 McGuffey printed text reads crisply across the wings!
    """
    bm = bmesh.new()
    # Build detailed 4-panel classic dart folded glider pointing along +Y (nose at Y=+L/2, tail at Y=-L/2)
    hl = length * 0.5
    hw = wingspan * 0.5
    keel_d = length * 0.115
    fold_x = wingspan * 0.09

    # Subdivide longitudinally (10 rows) for crisp aerodynamic camber & slight trailing curl
    rows = 10
    grid = []  # 7 columns across: L_tip, L_mid, L_fold, Keel_bot, R_fold, R_mid, R_tip
    for r in range(rows + 1):
        u = r / rows  # 0 = tail, 1 = sharp nose tip
        y = -hl + u * length
        taper = max(0.008, 1.0 - u)
        # Subtle upward trailing flutter & aerodynamic wing dihedral
        curl = 0.025 * length * ((1.0 - u) ** 2.2) * math.sin(u * 5.0)
        z_wing = 0.055 * length * (1.0 - u) + curl
        z_keel = -keel_d * (1.0 - u * 0.92)
        z_fold = 0.02 * length * (1.0 - u)

        xs = [
            -hw * taper,
            -hw * 0.55 * taper,
            -fold_x * taper,
            0.0,
            fold_x * taper,
            hw * 0.55 * taper,
            hw * taper,
        ]
        zs = [
            z_wing + 0.04 * hw * taper,
            z_wing + 0.015 * hw * taper,
            z_fold,
            z_keel,
            z_fold,
            z_wing + 0.015 * hw * taper,
            z_wing + 0.04 * hw * taper,
        ]
        row_v = [bm.verts.new((xs[c], y, zs[c])) for c in range(7)]
        grid.append(row_v)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for r in range(rows):
        for c in range(6):
            f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            for loop in f.loops:
                # Map wing coordinates cleanly onto 0..1 parchment UV space
                lu = (loop.vert.co.x / max(0.01, hw)) * 0.5 + 0.5
                lv = (loop.vert.co.y / max(0.01, length)) + 0.5
                loop[uv_layer].uv = (lu, lv)

    # Set Edge Crease = 1.0 along central keel (col 3) & wing fold edges (col 2 & col 4)
    crease_layer = bm.edges.layers.float.new("crease_edge")
    bm.edges.ensure_lookup_table()
    crease_verts = set()
    for r in range(rows + 1):
        crease_verts.add(grid[r][2])
        crease_verts.add(grid[r][3])
        crease_verts.add(grid[r][4])
    for e in bm.edges:
        if e.verts[0] in crease_verts and e.verts[1] in crease_verts:
            e[crease_layer] = 1.0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)

    sub = obj.modifiers.new("Subdiv", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    sub.use_creases = True

    sol = obj.modifiers.new("PaperThickness", "SOLIDIFY")
    sol.thickness = 0.0025
    sol.offset = 0.0

    bend = obj.modifiers.new("WingCamber", "SIMPLE_DEFORM")
    bend.deform_method = "BEND"
    bend.deform_axis = "X"
    bend.angle = math.radians(camber_deg)

    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def _create_open_antique_book(name, span_w, depth_h, mats, col, page_mat_keys):
    """
    Heroic Sculptural Open Hardcover Book:
    - Thick beveled embossed leather covers (harvested 8K gold-stamped book_encyclopedia_set_01_cover)
    - Brushed tarnished brass-gold corner clasps
    - 20 individually arched, fanned curved pages shaded with varied 1909 McGuffey scans + SSS=0.40!
    """
    root = bpy.data.objects.new(name, None)
    link_obj(root, col)

    hw = span_w * 0.5
    hd = depth_h * 0.5

    # 1. Open Hardcover Leather Boards (Left & Right angled upward like soaring wings + curved spine!)
    bm_cov = bmesh.new()
    # Cross-section across X from -hw to +hw (7 control points forming open V-wing book cover)
    xs = [-hw, -hw * 0.55, -hw * 0.14, 0.0, hw * 0.14, hw * 0.55, hw]
    zs = [0.22 * hw, 0.08 * hw, -0.02 * hw, -0.055 * hw, -0.02 * hw, 0.08 * hw, 0.22 * hw]
    rows_y = 6
    grid = []
    for r in range(rows_y + 1):
        y = -hd + (r / rows_y) * depth_h
        row = [bm_cov.verts.new((xs[c], y, zs[c])) for c in range(len(xs))]
        grid.append(row)
    uv = bm_cov.loops.layers.uv.new("UVMap")
    for r in range(rows_y):
        for c in range(len(xs) - 1):
            f = bm_cov.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            for lp in f.loops:
                lp[uv].uv = ((lp.vert.co.x / span_w) + 0.5, (lp.vert.co.y / depth_h) + 0.5)
    bmesh.ops.recalc_face_normals(bm_cov, faces=bm_cov.faces)
    cov_mesh = bpy.data.meshes.new(f"{name}_CoverMesh")
    bm_cov.to_mesh(cov_mesh)
    bm_cov.free()

    cov = bpy.data.objects.new(f"{name}_Cover", cov_mesh)
    cov.parent = root
    cov.data.materials.append(mats["book_leather"])
    sol = cov.modifiers.new("BoardThickness", "SOLIDIFY")
    sol.thickness = 0.028 * span_w
    sol.offset = -1.0
    bev = cov.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.006 * span_w
    bev.segments = 2
    set_smooth(cov, True)
    link_obj(cov, col)

    # Brushed Gold Corner Clasps (4 corners)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            cl = bpy.context.active_object
            cl.name = f"{name}_Clasp_{int(sx)}_{int(sy)}"
            cl.parent = root
            cl.location = (sx * hw * 0.96, sy * hd * 0.94, 0.21 * hw)
            cl.scale = (0.065 * span_w, 0.065 * span_w, 0.036 * span_w)
            cl.rotation_euler = (0.0, sx * math.radians(-18.0), 0.0)
            cl.data.materials.append(mats["tarnished_brass"])
            link_obj(cl, col)

    # 2. 20 Individually Arched, Fanned Curved Pages (10 left wing, 10 right wing!)
    page_w = hw * 0.94
    page_d = depth_h * 0.94
    for p_i in range(20):
        side = -1.0 if p_i < 10 else 1.0
        k = p_i % 10  # 0 (bottom flush) .. 9 (top soaring fanned page!)
        frac = k / 9.0
        bm_p = bmesh.new()
        nx_seg, ny_seg = 10, 6
        pgrid = []
        for iy in range(ny_seg + 1):
            v_y = (iy / ny_seg - 0.5) * page_d
            prow = []
            for ix in range(nx_seg + 1):
                u = ix / nx_seg  # 0 = spine gutter, 1 = outer page edge
                # Graceful arched page wing curve fanning progressively higher on top pages!
                arch = math.sin(u * math.pi * 0.85) * (0.10 + 0.22 * frac) * page_w
                lift = u * (0.14 + 0.34 * frac) * page_w
                flutter = 0.025 * page_w * math.sin(u * 4.5 + v_y * 3.0 + p_i) * u
                px = side * u * page_w * (1.0 - 0.14 * frac)
                pz = 0.015 * k * (0.04 * span_w) + arch + lift + flutter
                prow.append(bm_p.verts.new((px, v_y, pz)))
            pgrid.append(prow)
        puv = bm_p.loops.layers.uv.new("UVMap")
        for iy in range(ny_seg):
            for ix in range(nx_seg):
                f = bm_p.faces.new((pgrid[iy][ix], pgrid[iy][ix + 1], pgrid[iy + 1][ix + 1], pgrid[iy + 1][ix]))
                for lp in f.loops:
                    lu = abs(lp.vert.co.x) / max(0.01, page_w)
                    lv = (lp.vert.co.y / max(0.01, page_d)) + 0.5
                    lp[puv].uv = (lu, lv)
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        pmesh = bpy.data.meshes.new(f"{name}_Page_{p_i:02d}_Mesh")
        bm_p.to_mesh(pmesh)
        bm_p.free()
        pobj = bpy.data.objects.new(f"{name}_Page_{p_i:02d}", pmesh)
        pobj.parent = root
        mat_key = page_mat_keys[p_i % len(page_mat_keys)]
        pobj.data.materials.append(mats[mat_key])
        set_smooth(pobj, True)
        link_obj(pobj, col)

    return root


def _create_loose_curved_page(name, w, h, mat, col, rng):
    """Gracefully S-curved 2:3 1909 McGuffey parchment page fluttering in the aerodynamic wake."""
    bm = bmesh.new()
    nx, ny = 6, 8
    amp_x = rng.uniform(0.06, 0.16) * w
    amp_y = rng.uniform(0.08, 0.22) * h
    phase = rng.uniform(0.0, 6.28)
    grid = []
    for iy in range(ny + 1):
        v = iy / ny
        y = (v - 0.5) * h
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * w
            z = amp_x * math.sin(u * math.pi + phase) + amp_y * math.sin(v * math.pi * 1.4)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    uv = bm.loops.layers.uv.new("UVMap")
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            for lp in f.loops:
                lp[uv].uv = ((lp.vert.co.x / w) + 0.5, (lp.vert.co.y / h) + 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def build_vehicles_of_escape(col_vehicles, mats):
    """
    ZONE 4 & 5 — Hero Rescue Paper Airplane + Upper-Right Squadron Paper Airplanes +
    3 Sculptural Open Antique Hardcover Books + 32 Trailing Loose 1909 McGuffey Pages.
    Returns exact sky-rider anchor transforms so children ride each vessel cleanly!
    """
    page_keys = [k for k in mats.keys() if k.startswith("parchment_")]
    rng = random.Random(1909)

    # 1. HERO RESCUE PAPER AIRPLANE (~3.1m wingspan, banking steeply upward-right into the golden sky!)
    hero_plane = _create_folded_paper_airplane(
        "Hero_RescuePaperAirplane",
        length=3.25,
        wingspan=2.85,
        mat=mats["parchment_7"],
        col=col_vehicles,
        camber_deg=14.0,
    )
    hero_plane.location = Vector((2.90, -1.25, 5.26))
    hero_plane.rotation_euler = (math.radians(18.0), math.radians(-24.0), math.radians(-38.0))

    # 2. UPPER-RIGHT SKY SQUADRON: 3 Sculptural Open Antique Hardcover Books + 3 Smaller Folded Paper Airplanes
    sky_rider_anchors = []

    books_spec = [
        # (name, loc, span_w, depth_h, rot_deg, rider_scale)
        ("Sky_OpenBook_01", Vector((3.35, 3.6, 8.25)), 2.05, 1.48, (22.0, -24.0, -26.0), 1.32),
        ("Sky_OpenBook_02", Vector((4.85, 6.8, 10.15)), 1.85, 1.34, (26.0, -18.0, -34.0), 1.22),
        ("Sky_OpenBook_03", Vector((2.65, 8.4, 11.20)), 1.65, 1.20, (24.0, -28.0, -18.0), 1.12),
    ]
    book_yaw_off = (-5.0, 4.0, -3.0)
    for i, (nm, loc, sw, dh, rot, rsc) in enumerate(books_spec):
        bk = _create_open_antique_book(nm, sw, dh, mats, col_vehicles, page_keys[i:] + page_keys[:i])
        bk.location = loc
        bk.rotation_euler = tuple(math.radians(a) for a in rot)
        bpy.context.view_layer.update()
        # Sit in the open gutter near the front edge, facing the viewer, legs over the edge.
        seat_local = Vector((0.0, -dh * 0.42, 0.0054 * sw + 0.02))
        sky_rider_anchors.append({
            "vehicle": bk,
            "seat_local": seat_local,
            "seat_world": bk.matrix_world @ seat_local,
            "rider_rot_deg": (8.0 + rot[0] * 0.12, rot[1] * 0.22, rot[2] + book_yaw_off[i]),
            "rider_scale": rsc,
        })

    planes_spec = [
        ("Sky_PaperPlane_01", Vector((1.75, 4.4, 8.85)), 2.25, 1.95, (28.0, -16.0, -35.0), 1.28, "parchment_11"),
        ("Sky_PaperPlane_02", Vector((4.40, 5.2, 7.65)), 2.15, 1.85, (24.0, -24.0, -28.0), 1.26, "parchment_14"),
        ("Sky_PaperPlane_03", Vector((5.85, 9.5, 11.95)), 1.80, 1.55, (30.0, -14.0, -40.0), 1.05, "parchment_17"),
    ]
    plane_yaw_off = (3.0, -4.0, 2.0)
    for i, (nm, loc, ln, ws, rot, rsc, mkey) in enumerate(planes_spec):
        pl = _create_folded_paper_airplane(nm, ln, ws, mats[mkey], col_vehicles, camber_deg=10.0)
        pl.location = loc
        pl.rotation_euler = tuple(math.radians(a) for a in rot)
        bpy.context.view_layer.update()
        # Sit in the tail notch (between the two fold ridges), facing the viewer.
        u_seat = 0.30
        seat_local = Vector((0.0, -ln * (0.5 - u_seat), 0.02 * ln * (1.0 - u_seat) + 0.015))
        sky_rider_anchors.append({
            "vehicle": pl,
            "seat_local": seat_local,
            "seat_world": pl.matrix_world @ seat_local,
            "rider_rot_deg": (10.0 + rot[0] * 0.10, rot[1] * 0.22, rot[2] + plane_yaw_off[i]),
            "rider_scale": rsc,
        })

    # 3. 32 Loose Gracefully S-Curved 1909 McGuffey Parchment Pages trailing in a sweeping aerodynamic wake!
    # Arc from lower-right (behind hero rescue airplane) curving up through the open books into the golden cloud break!
    for i in range(32):
        t = i / 31.0
        # Sweeping S-curve wake behind hero plane up into upper-right sky
        if i < 14:
            u = i / 13.0
            px = 2.65 + u * 2.10 + rng.uniform(-0.65, 0.65)
            py = -0.30 + u * 2.40 + rng.uniform(-0.60, 0.60)
            pz = 3.65 + u * 3.20 + math.sin(u * 4.0) * 0.45 + rng.uniform(-0.35, 0.35)
        else:
            u = (i - 14) / 17.0
            px = 1.85 + u * 4.65 + rng.uniform(-0.95, 0.95)
            py = 2.60 + u * 7.80 + rng.uniform(-0.90, 0.90)
            pz = 6.40 + u * 6.20 + rng.uniform(-0.55, 0.55)
        pw = rng.uniform(0.24, 0.40)
        ph = pw * 1.48  # authentic 2:3 primer page ratio
        mkey = page_keys[i % len(page_keys)]
        pg = _create_loose_curved_page(f"Trailing_McGuffeyPage_{i:02d}", pw, ph, mats[mkey], col_vehicles, rng)
        pg.location = (px, py, pz)
        pg.rotation_euler = (
            math.radians(rng.uniform(25, 115)),
            math.radians(rng.uniform(-55, 55)),
            math.radians(rng.uniform(-75, 75)),
        )

    return {
        "hero_plane": hero_plane,
        "sky_rider_anchors": sky_rider_anchors,
    }
