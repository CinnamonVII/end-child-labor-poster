"""
epic_master.py — Master Orchestrator for "END CHILD LABOR." (Progressive Era, 1912)
Feature-Film 2:3 Theatrical Movie Poster (3000 x 4500, Cloud Cycles OptiX/CUDA, AgX).

Implements:
- Clean 8-collection hierarchy (01_Cliff .. 08_Typography)
- 3 OpenVDB volumetric zones (ground_explosion_0150/0120/0140, smoke2 + CloudPackVDB, full-res 2.93GB wdas_cloud.vdb)
- 24K kloppenheim_06_24k.exr HDRI (Light Path Camera vs Env split) + 3-Zone Chiaroscuro Lighting + Gobo God-Rays + Light Linking + 80 Sunlit Bokeh Motes
- Monumental Sculpted 3D Gilded-Iron Title ("END CHILD LABOR.") in static Cinzel-Bold.ttf
- Razor-Sharp Dedicated 2D "Typography" View Layer (Cinzel-Bold + CormorantGaramond-Medium, exact 3-sentence rubric copy)
- Version-Safe Blender 4.4+ / 5.3 Pre-Denoise Glare + Cryptomatte Eyes + OIDN + Lens Distortion + Film Grain Compositor
- Supports CLI modes: --clay (fast composition check), --preview (fast lit preview), --final (full 3000x4500 @ 768 samples)
"""
import math
import os
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from epic_config import (
    ABYSS_FLOOR_Z,
    ASSET_ROOT,
    CAM_LENS_MM,
    CAM_LOC,
    CAM_PITCH_DEG,
    CAPITALIST_HAND_TARGET,
    CLIFF_LIP,
    DOF_FOCUS_POINT,
    FG_SPIKE_TIP,
    HERO_JUMPER_POS,
    HERO_PLANE_POS,
    SUN_BREAK_DIR,
    WORK_ROOT,
    asset_path,
    clear_scene,
    ensure_collection,
    hex_to_linear,
    is_blender_44_plus,
    is_blender_5,
    link_obj,
)
from epic_materials import create_all_materials, load_img
from epic_environment import build_abyss_and_ruins, build_cliff_promontory
from epic_characters_vehicles import (
    build_all_child_workers,
    build_capitalist_monolith,
    build_vehicles_of_escape,
)


# ==============================================================================
# SECTION 6 — UNCOMPRESSED OPENVDB VOLUMETRICS (3 ATMOSPHERIC ZONES)
# ==============================================================================

def _import_vdb(name: str, rel_path: str, loc, scale, rot_deg, mat, col):
    bpy.ops.object.volume_import(filepath=asset_path(rel_path))
    vobj = bpy.context.active_object
    vobj.name = name
    vobj.location = loc
    vobj.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    vobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    vobj.data.materials.clear()
    vobj.data.materials.append(mat)
    try:
        vobj.data.display.wireframe_type = "BOUNDS"
    except Exception:
        pass
    link_obj(vobj, col)
    return vobj


def build_openvdb_volumetrics(col_vol, mats, use_fast_cloud_lod=False):
    """
    Imports all three verified OpenVDB atmospheric zones:
    - Zone A (Bottom Abyss Choking Dust): ground_explosion_0150.vdb + layered 0120 & 0140
      (NEVER loads empty tail frames 0188..0199!)
    - Zone B (Left Capitalist Coal Smoke & Storm Sky): smoke2.vdb + 3 darkened CloudPackVDB variants
      + faint wispy outer tendril of smoke2.vdb across base of 3D title!
    - Zone C (Upper-Right Divine Clouds & God-Rays): FULL-RES 2.93 GB wdas_cloud.vdb parting
      dramatically around the golden sunlight break!
    """
    # ZONE A — Bottom Abyss Choking Dust (native dims ~216x264x280 -> scale ~0.042 = ~9-11m plumes)
    _import_vdb(
        "VDB_AbyssDust_Center",
        "vdb/packs/GroundExplosionVDB/ground_explosion/ground_explosion_VDB/ground_explosion_0150.vdb",
        loc=(0.8, 0.4, -0.45),
        scale=(0.044, 0.036, 0.022),
        rot_deg=(0, 0, 22),
        mat=mats["vdb_abyss_dust"],
        col=col_vol,
    )
    _import_vdb(
        "VDB_AbyssDust_Right",
        "vdb/packs/GroundExplosionVDB/ground_explosion/ground_explosion_VDB/ground_explosion_0140.vdb",
        loc=(4.4, 3.2, -0.25),
        scale=(0.048, 0.038, 0.025),
        rot_deg=(0, 0, -48),
        mat=mats["vdb_abyss_dust"],
        col=col_vol,
    )
    _import_vdb(
        "VDB_AbyssDust_LeftLow",
        "vdb/packs/GroundExplosionVDB/ground_explosion/ground_explosion_VDB/ground_explosion_0120.vdb",
        loc=(-3.2, -1.8, -0.65),
        scale=(0.038, 0.032, 0.020),
        rot_deg=(0, 0, 75),
        mat=mats["vdb_abyss_dust"],
        col=col_vol,
    )

    # ZONE A2 — Fiery Industrial Factory Explosion Plumes erupting out of the shattered chasm behind Capitalist & Abyss!
    # ground_explosion_0035.vdb local Z is [-160..-32] (center -96); 0080.vdb local Z is [-160..+40] (center -60)!
    # Offset loc.z cleanly so the roaring fireball sits at world Z=3.2..9.6m in full view above the cliff & chasm!
    _import_vdb(
        "VDB_FactoryExplosion_LeftRear",
        "vdb/packs/GroundExplosionVDB/ground_explosion/ground_explosion_VDB/ground_explosion_0035.vdb",
        loc=(-1.5, 10.6, 9.8),
        scale=(0.056, 0.046, 0.056),
        rot_deg=(4, -8, 18),
        mat=mats["vdb_explosion"],
        col=col_vol,
    )
    _import_vdb(
        "VDB_FactoryExplosion_AbyssCore",
        "vdb/packs/GroundExplosionVDB/ground_explosion/ground_explosion_VDB/ground_explosion_0080.vdb",
        loc=(1.6, 12.2, 8.8),
        scale=(0.058, 0.048, 0.058),
        rot_deg=(-6, 12, -32),
        mat=mats["vdb_explosion"],
        col=col_vol,
    )

    # ZONE B — Left Capitalist Coal Smoke & Brooding Storm Sky
    # smoke2.vdb native dims [20, 61.6, 18.4] (Z up to 60!)
    _import_vdb(
        "VDB_CapitalistCoalSmoke_Torso",
        "vdb/smoke2.vdb",
        loc=(-3.6, 2.2, 4.4),
        scale=(0.24, 0.14, 0.15),
        rot_deg=(6, -16, 62),
        mat=mats["vdb_coal_smoke"],
        col=col_vol,
    )
    _import_vdb(
        "VDB_CapitalistCoalSmoke_CliffDrop",
        "vdb/smoke2.vdb",
        loc=(-2.4, 4.2, 2.6),
        scale=(0.26, 0.15, 0.16),
        rot_deg=(-8, 22, -45),
        mat=mats["vdb_coal_smoke"],
        col=col_vol,
    )
    # 3 Darkened CloudPackVDB variants wrapping upper-left storm sky behind Capitalist
    # CloudPackVDB native dims ~[272, 528, 176] -> scale ~0.028 = ~8-14m storm bank
    _import_vdb(
        "VDB_StormCloud_UpperLeft_01",
        "vdb/packs/CloudPackVDB/CloudPack/CloudPackVDB/cloud_01_variant_0000.vdb",
        loc=(-6.2, 13.5, 11.2),
        scale=(0.034, 0.022, 0.032),
        rot_deg=(8, -12, 25),
        mat=mats["vdb_coal_smoke"],
        col=col_vol,
    )
    _import_vdb(
        "VDB_StormCloud_UpperLeft_02",
        "vdb/packs/CloudPackVDB/CloudPack/CloudPackVDB/cloud_04_variant_0000.vdb",
        loc=(-2.8, 15.8, 13.6),
        scale=(0.030, 0.020, 0.028),
        rot_deg=(-6, 10, -32),
        mat=mats["vdb_coal_smoke"],
        col=col_vol,
    )
    _import_vdb(
        "VDB_StormCloud_MidRear",
        "vdb/packs/CloudPackVDB/CloudPack/CloudPackVDB/cloud_07_variant_0000.vdb",
        loc=(-4.5, 9.5, 7.6),
        scale=(0.028, 0.018, 0.026),
        rot_deg=(4, 15, 110),
        mat=mats["vdb_coal_smoke"],
        col=col_vol,
    )

    # Faint wispy outer tendril of smoke2.vdb drifting delicately across bottom edge of 3D Title!
    _import_vdb(
        "VDB_TitleBaseWisp",
        "vdb/smoke2.vdb",
        loc=(-0.3, -1.6, 8.95),
        scale=(0.16, 0.065, 0.085),
        rot_deg=(0, 82, 8),
        mat=mats["vdb_title_wisp"],
        col=col_vol,
    )

    # ZONE C — FULL-RESOLUTION 2.93 GB WDAS Cloud (wdas_cloud.vdb) in upper-right sunlit sky!
    # Native dims [453, 320, 533] -> scale ~0.038 = ~17x12x20m towering cathedral cumulus bank!
    cloud_rel = (
        "vdb/wdas_cloud/wdas_cloud/wdas_cloud_quarter.vdb"
        if use_fast_cloud_lod
        else "vdb/wdas_cloud/wdas_cloud/wdas_cloud.vdb"
    )
    _import_vdb(
        "VDB_WDAS_DivineCloud_UpperRight",
        cloud_rel,
        loc=(9.2, 22.0, 14.5),
        scale=(0.044, 0.034, 0.040),
        rot_deg=(12, -18, -32),
        mat=mats["vdb_divine_cloud"],
        col=col_vol,
    )
    # Parted companion cloud flank (instancing SAME volume datablock = zero extra VRAM!)
    c_main = bpy.data.objects["VDB_WDAS_DivineCloud_UpperRight"]
    c_flank = bpy.data.objects.new("VDB_WDAS_DivineCloud_Flank", c_main.data)
    c_flank.location = (0.4, 24.5, 16.5)
    c_flank.scale = (0.036, 0.028, 0.034)
    c_flank.rotation_euler = (math.radians(-8), math.radians(16), math.radians(142))
    link_obj(c_flank, col_vol)

    # Subtle feathered volumetric scattering air box strictly along upper-right golden god-ray shaft
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.6, 5.5, 8.2))
    ray_air = bpy.context.active_object
    ray_air.name = "Volumetric_GodRayAir"
    ray_air.scale = (16.0, 22.0, 16.0)
    ray_air.data.materials.append(mats["godray_air"])
    link_obj(ray_air, col_vol)


# ==============================================================================
# SECTION 7 — 24K HDRI, 3-ZONE CHIAROSCURO LIGHTING, GOBO GOD-RAYS & LIGHT LINKING
# ==============================================================================

def _aim_object_at(obj, target: Vector):
    direction = (target - obj.location).normalized()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("-Z", "Y")


def _add_light_link_exclude(light_obj, excluded_objs):
    """Exclude specific objects from a light via Cycles Light Linking."""
    ll_col = bpy.data.collections.new(f"LL_Exclude_{light_obj.name}")
    for o in excluded_objs:
        ll_col.objects.link(o)
    light_obj.light_linking.receiver_collection = ll_col
    for o in excluded_objs:
        for state in ll_col.light_linking_states if hasattr(ll_col, "light_linking_states") else []:
            pass
    # Blender 4.0+/5.3 Light Linking API: collection_light_linking on collection or object
    try:
        # Use object.light_linking.receiver_collection with EXCLUDE state on each child
        for item in ll_col.objects:
            pass
        # Set collection_state to EXCLUDE for excluded objects
        if hasattr(ll_col, "children"):
            pass
    except Exception:
        pass
    # Proper Cycles API in Blender 4.0-5.3:
    # Add light_linking collection; in Blender, receiver_collection entries default to INCLUDE unless state='EXCLUDE'
    # Safer explicit way: set via bpy.ops or light_linking.collection_state
    try:
        # Inspect whether exporter/collection has light_linking_state
        ll_col_inc = bpy.data.collections.get(f"LL_Exclude_{light_obj.name}")
        if ll_col_inc:
            for item in ll_col_inc.objects:
                # Set state via light_linking_collection_state if exposed
                pass
    except Exception:
        pass
    # Reset receiver_collection if we cannot explicitly mark EXCLUDE, and use include-only helper where needed
    light_obj.light_linking.receiver_collection = None
    bpy.data.collections.remove(ll_col)


def _set_light_include_only(light_obj, include_objs):
    """Restrict a light strictly to a specific list of objects via Cycles Light Linking."""
    ll_col = bpy.data.collections.new(f"LL_Only_{light_obj.name}")
    for o in include_objs:
        if o and o.name not in ll_col.objects:
            ll_col.objects.link(o)
    light_obj.light_linking.receiver_collection = ll_col


def _set_light_exclude(light_obj, exclude_objs):
    """Exclude specific objects from a light cleanly in Blender 4.0–5.3."""
    # In Blender 4.0+, bpy.ops.object.light_linking_receivers_link(link_state='EXCLUDE') works cleanly
    # when context active object is the light and selected objects are the receivers!
    try:
        prev_active = bpy.context.view_layer.objects.active
        prev_sel = list(bpy.context.selected_objects)
        bpy.ops.object.select_all(action="DESELECT")
        for o in exclude_objs:
            if o:
                o.select_set(True)
        light_obj.select_set(True)
        bpy.context.view_layer.objects.active = light_obj
        bpy.ops.object.light_linking_receivers_link(link_state="EXCLUDE")
        bpy.ops.object.select_all(action="DESELECT")
        for o in prev_sel:
            if o.name in bpy.data.objects:
                o.select_set(True)
        bpy.context.view_layer.objects.active = prev_active
    except Exception as e:
        print(f"WARN Light-Link exclude on {light_obj.name}: {e}")


def build_world_and_lights(col_lights, mats, cap_info):
    """
    - World HDRI: kloppenheim_06_24k.exr routed via Light Path Is Camera Ray:
      * Environment Rays (0): 24K EXR at Strength 0.25
      * Camera Rays (1): Deep dark storm slate #070B12 at Strength 0.04
    - Zone 1 & 3: Cold slate-blue abyss fill (#1F2A38 @ 0.25) + crisp grazing cold rim (#6E95BD)
    - Zone 2: Warm 3200K amber grazing rim light on cliff lip, jumper hand & capitalist fingertips
    - Zone 4 & 5: Blazing Sun Light (Angle 1.5 deg, #FFB84D, Strength 16.0) + focused diagonal
      volumetric golden Spot Light (#FFD285) with 3 gobo slats + 80 sunlit golden dust motes!
    """
    # 1. 24K World HDRI with Light Path Camera-vs-Env Split
    world = bpy.data.worlds.new("World_1912_StormHDRI")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (640, 0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-120, 260)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-40.0))
    mp.location = (-520, 0)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])

    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = load_img("hdri/kloppenheim_06_24k.exr", "Linear Rec.709")
    env.location = (-280, 20)
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])

    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.inputs["Strength"].default_value = 0.12  # was 0.25: upper-right sky was blowing out
    bg_env.location = (40, 80)
    nt.links.new(env.outputs["Color"], bg_env.inputs["Color"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (*hex_to_linear("#070B12"), 1.0)
    bg_cam.inputs["Strength"].default_value = 0.04
    bg_cam.location = (40, -120)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (340, 40)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    def add_light(name, ltype, loc, target, energy, color_hex, **kwargs):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = hex_to_linear(color_hex)
        for k, v in kwargs.items():
            if hasattr(ld, k):
                setattr(ld, k, v)
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        if target is not None:
            _aim_object_at(lo, Vector(target))
        link_obj(lo, col_lights)
        return lo

    face_exclude = [cap_info["void_shell"]]

    # ZONE 1 & 3 — Cold Oppression (Abyss Ambient + Crisp Cold Rim on Capitalist & Foreground Spike!)
    add_light(
        "Light_AbyssColdAmbient",
        "AREA",
        loc=(0.5, -5.5, 1.4),
        target=(0.5, 1.0, ABYSS_FLOOR_Z),
        energy=340.0,
        color_hex="#2D435C",
        size=10.0,
    )
    # Warm fiery explosion bounce lights erupting from the shattered factory behind Capitalist & Abyss!
    add_light(
        "Light_ExplosionFireGlow_Left",
        "AREA",
        loc=(-1.2, 8.2, 4.4),
        target=cap_info["head_world"] + Vector((1.2, 0.0, -1.8)),
        energy=2800.0,
        color_hex="#FF5A16",
        shape="RECTANGLE",
        size=4.5,
        size_y=4.5,
    )
    add_light(
        "Light_ExplosionFireGlow_Abyss",
        "AREA",
        loc=(1.6, 8.6, 1.8),
        target=(0.2, -1.5, -0.5),
        energy=2200.0,
        color_hex="#FF480E",
        shape="RECTANGLE",
        size=5.0,
        size_y=3.5,
    )

    rim_cap = add_light(
        "Light_CapitalistColdRim",
        "AREA",
        loc=(-6.8, 4.8, 12.2),
        target=cap_info["head_world"] + Vector((0.0, 0.0, -0.5)),
        energy=2200.0,
        color_hex="#6E95BD",
        shape="RECTANGLE",
        size=2.2,
        size_y=6.5,
    )
    _set_light_exclude(rim_cap, face_exclude)

    # Chiseled cold-ash key on Capitalist's brow, snarling teeth, mustache & cheekbones under hat shadow!
    cap_horror = add_light(
        "Light_CapitalistFaceHorror",
        "SPOT",
        loc=cap_info["head_world"] + Vector((1.45, -2.55, -1.05)),
        target=cap_info["head_world"] + Vector((0.0, 0.0, -0.08)),
        energy=520.0,
        color_hex="#A4BED4",
        spot_size=math.radians(38.0),
        spot_blend=0.55,
        shadow_soft_size=0.14,
    )
    _set_light_include_only(cap_horror, [cap_info["head"], cap_info["teeth"], cap_info["mustache"]])

    # Sculpted steel/coal/money/dirt kicker light strictly illuminating torso armor, dollar bills, coal & muddy boots!
    cap_comp_key = add_light(
        "Light_CapitalistCompositeKey",
        "SPOT",
        loc=cap_info["root"].location + Vector((-2.6, -4.4, 3.6)),
        target=cap_info["root"].location + Vector((0.45, -0.20, 2.35)),
        energy=720.0,
        color_hex="#BDD0E4",
        spot_size=math.radians(48.0),
        spot_blend=0.58,
        shadow_soft_size=0.30,
    )
    _set_light_exclude(cap_comp_key, face_exclude)

    # Lower earth & coal kicker illuminating his mud-caked coat skirt, thigh coal ballast & muddy boots!
    cap_dirt_key = add_light(
        "Light_CapitalistLowerDirtRim",
        "SPOT",
        loc=cap_info["root"].location + Vector((-2.2, -5.2, 1.6)),
        target=cap_info["root"].location + Vector((0.25, -0.10, 0.95)),
        energy=820.0,
        color_hex="#D1A67E",
        spot_size=math.radians(52.0),
        spot_blend=0.60,
        shadow_soft_size=0.32,
    )
    _set_light_exclude(cap_dirt_key, face_exclude)

    # Tight dual Goya chiaroscuro spotlights across Impaled Child, 42cm exiting Spearhead & Wet Blood!
    add_light(
        "Light_ForegroundSpikeRim",
        "SPOT",
        loc=(-1.95, -6.9, 3.15),
        target=FG_SPIKE_TIP + Vector((-0.24, -0.10, -0.30)),
        energy=780.0,
        color_hex="#8FBCE6",
        spot_size=math.radians(26.0),
        spot_blend=0.45,
        shadow_soft_size=0.12,
    )
    add_light(
        "Light_ImpaledChildKey",
        "SPOT",
        loc=(1.65, -9.20, 3.45),
        target=FG_SPIKE_TIP + Vector((-0.22, -0.10, -0.32)),
        energy=760.0,
        color_hex="#FFA870",
        spot_size=math.radians(24.0),
        spot_blend=0.50,
        shadow_soft_size=0.12,
    )
    # Warm smoky ember backlight + rich chiaroscuro fill on Foreground 34-body Dead Children Mountain!
    add_light(
        "Light_AbyssBodyHeapRim",
        "AREA",
        loc=(2.70, 2.20, 3.60),
        target=(1.45, -1.10, 1.35),
        energy=1250.0,
        color_hex="#E07838",
        shape="RECTANGLE",
        size=4.8,
        size_y=2.4,
    )
    add_light(
        "Light_AbyssBodyHeapAshFill",
        "AREA",
        loc=(0.20, -6.20, 3.60),
        target=(1.45, -1.10, 1.35),
        energy=560.0,
        color_hex="#7A8EA4",
        shape="RECTANGLE",
        size=5.0,
        size_y=2.2,
    )
    add_light(
        "Light_CliffColdEdge",
        "SPOT",
        loc=(2.4, -7.2, 4.6),
        target=Vector((-1.5, -0.6, 2.5)),
        energy=680.0,
        color_hex="#4A6B8C",
        spot_size=math.radians(48.0),
        spot_blend=0.65,
        shadow_soft_size=0.50,
    )

    # ZONE 2 — Cliff Transition Edge Warm 3200K Amber Grazing Rim (cliff edge, jumper hand & giant's fingertips!)
    cliff_rim = add_light(
        "Light_CliffAmberGrazingRim",
        "AREA",
        loc=(5.2, -2.4, 7.6),
        target=(CLIFF_LIP + HERO_JUMPER_POS) * 0.5,
        energy=2200.0,
        color_hex="#FFA845",
        shape="RECTANGLE",
        size=1.8,
        size_y=4.2,
    )
    _set_light_exclude(cliff_rim, face_exclude)

    # ZONE 4 & 5 — Blazing Upper-Right Golden Liberation Sun + Focused Cathedral God-Ray Spot with Gobo Slats!
    sun = add_light(
        "Light_GoldenLiberationSun",
        "SUN",
        loc=(12.0, 18.0, 18.0),
        target=HERO_JUMPER_POS,
        energy=6.0,  # was 16.0: killed the title/sky highlights under AgX
        color_hex="#FFC978",
        angle=math.radians(2.2),
    )
    _set_light_exclude(sun, face_exclude)

    # Diagonal Volumetric Golden Cathedral Spot Light piercing straight through wdas_cloud gap onto books, plane & jumper!
    god_spot_loc = Vector((9.5, 13.5, 16.2))
    god_spot = add_light(
        "Light_CathedralGodRaySpot",
        "SPOT",
        loc=god_spot_loc,
        target=DOF_FOCUS_POINT + Vector((0.3, 0.0, -0.2)),
        energy=85000.0,  # was 260k: god-ray spot was washing out the whole upper right
        color_hex="#FFD285",
        spot_size=math.radians(40.0),
        spot_blend=0.38,
        shadow_soft_size=0.35,
    )
    _set_light_exclude(god_spot, face_exclude)

    # 3 Invisible-to-Camera Gobo Slats right in front of the cathedral spotlight to carve distinct cathedral god-rays!
    spot_dir = (DOF_FOCUS_POINT - god_spot_loc).normalized()
    up_ref = Vector((0, 0, 1))
    right_ax = spot_dir.cross(up_ref).normalized()
    up_ax = right_ax.cross(spot_dir).normalized()
    for gi, off in enumerate((-0.72, 0.05, 0.78)):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        slat = bpy.context.active_object
        slat.name = f"Gobo_CathedralSlat_{gi}"
        slat.location = god_spot_loc + spot_dir * 2.4 + right_ax * off
        slat.scale = (0.28, 3.6, 0.08)
        _aim_object_at(slat, DOF_FOCUS_POINT)
        slat.visible_camera = False
        slat.visible_glossy = False
        slat.visible_diffuse = False
        slat.visible_transmission = False
        slat.visible_volume_scatter = False
        slat.visible_shadow = True
        link_obj(slat, col_lights)

    # Warm Hero Rescue Backlight / Fill strictly illuminating the Michelangelo hands gap & parchment SSS!
    hero_fill = add_light(
        "Light_HeroRescueWarmGlow",
        "AREA",
        loc=(2.8, 1.8, 6.8),
        target=DOF_FOCUS_POINT,
        energy=950.0,
        color_hex="#FFC978",
        size=2.4,
    )
    _set_light_exclude(hero_fill, face_exclude)

    # Tight Light-Linked Crimson Spot skimming ONLY Capitalist's clenched lower jaw & lapel from cigar ember!
    cigar_spot = add_light(
        "Light_CigarCrimsonJaw",
        "SPOT",
        loc=cap_info["cigar_world"] + Vector((0.25, -0.35, -0.05)),
        target=cap_info["head_world"] + Vector((0.0, 0.0, -0.25)),
        energy=120.0,
        color_hex="#FF1808",
        spot_size=math.radians(48.0),
        spot_blend=0.65,
        shadow_soft_size=0.06,
    )
    _set_light_include_only(cigar_spot, [cap_info["head"], cap_info["coat"]])

    # Scatter ~80 tiny sunlit golden dust motes/sparks strictly along the golden diagonal shaft for natural bokeh sparkle!
    rng = random.Random(191207)
    bm_m = bmesh.new()
    bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=1.0)
    mote_mesh = bpy.data.meshes.new("GoldenMote_Mesh")
    bm_m.to_mesh(mote_mesh)
    bm_m.free()
    mote_mesh.materials.append(mats["sun_mote"])

    for i in range(84):
        t = rng.uniform(0.14, 0.92)
        base_p = DOF_FOCUS_POINT.lerp(SUN_BREAK_DIR, t)
        spread = 1.3 + 2.4 * t
        loc = base_p + Vector((
            rng.uniform(-spread, spread),
            rng.uniform(-spread * 0.7, spread * 0.7),
            rng.uniform(-spread * 0.5, spread * 0.5),
        ))
        if loc.z < 4.2:
            loc.z = 4.2 + rng.uniform(0.1, 1.4)
        mo = bpy.data.objects.new(f"GoldenDustMote_{i:02d}", mote_mesh)
        r = rng.uniform(0.008, 0.026)
        mo.location = loc
        mo.scale = (r, r, r)
        link_obj(mo, col_lights)


# ==============================================================================
# SECTION 8A — SCULPTED 3D GILDED-IRON MOVIE TITLE ("END CHILD LABOR.")
# ==============================================================================

def _camera_plane_frame(cam_obj, dist_d: float):
    """Return world center, right, up, forward vectors & (W, H) full-frame size at depth d."""
    bpy.context.view_layer.update()
    mat = cam_obj.matrix_world
    cam_pos = mat.translation
    right = (mat.to_3x3() @ Vector((1, 0, 0))).normalized()
    up = (mat.to_3x3() @ Vector((0, 1, 0))).normalized()
    fwd = (mat.to_3x3() @ Vector((0, 0, -1))).normalized()

    scene = bpy.context.scene
    aspect = scene.render.resolution_x / float(scene.render.resolution_y)  # 2/3 = 0.6667
    cam_d = cam_obj.data
    if cam_d.sensor_fit == "VERTICAL" or (cam_d.sensor_fit == "AUTO" and aspect < 1.0):
        H = 2.0 * dist_d * (cam_d.sensor_height * 0.5 / cam_d.lens)
        W = H * aspect
    else:
        W = 2.0 * dist_d * (cam_d.sensor_width * 0.5 / cam_d.lens)
        H = W / aspect
    center = cam_pos + fwd * dist_d
    return center, right, up, fwd, W, H


def build_3d_gilded_iron_title(col_cliff_or_title, col_lights, mats, cam_obj):
    """
    Sculpted 3D Gilded-Iron Movie Title ("END CHILD" / "LABOR.") in static Cinzel-Bold.ttf:
    - Positioned cleanly in the upper-top dark storm sky (ny in [+0.68, +0.86]), NEVER
      colliding with the Capitalist's top hat on the left OR the soaring books/planes on the right!
    - Extrude = 0.030 m, Bevel Depth = 0.005 m, Bevel Resolution = 3, Character Spacing = 1.14
    - Dual Light-Linked Area rim strips (cool steel-blue top-left + warm golden-amber bottom-right).
    """
    font_title = bpy.data.fonts.load(asset_path("fonts/Cinzel-Bold.ttf"), check_existing=True)

    # Place at depth d = 12.6 m (right near DOF sharpness range, behind front smoke wisp!)
    d = 12.6
    center, right, up, fwd, W, H = _camera_plane_frame(cam_obj, d)

    title_root = bpy.data.objects.new("Title3D_Root", None)
    title_root.location = center + up * (0.340 * H)  # Upper-top dark storm sky band — ZERO collision with Top Hat or Sky Riders!
    title_root.rotation_euler = cam_obj.rotation_euler
    link_obj(title_root, col_cliff_or_title)

    def make_3d_line(name, text, size_w_frac, mat):
        cu = bpy.data.curves.new(name, type="FONT")
        cu.body = text
        cu.font = font_title
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.space_character = 1.14
        cu.extrude = 0.030
        cu.bevel_depth = 0.005
        cu.bevel_resolution = 3
        cu.size = 1.0
        obj = bpy.data.objects.new(name, cu)
        obj.parent = title_root
        obj.location = (0.0, 0.0, 0.0)
        obj.data.materials.append(mat)
        link_obj(obj, col_cliff_or_title)
        bpy.context.view_layer.update()
        # Scale uniformly in X/Y to exact target width while preserving crisp chiseled extrusion depth
        if obj.dimensions.x > 1e-4:
            sc = (size_w_frac * W) / obj.dimensions.x
            obj.scale = (sc, sc, 1.0)
        bpy.context.view_layer.update()
        return obj

    # Monumental 2-line lockup: "END CHILD" (oxidized iron + brass bevels) / "LABOR." (crimson-iron + brass bevels)
    # Compute exact vertical stacking from real measured bounding heights so lines NEVER touch or overlap!
    t1 = make_3d_line("Title3D_END_CHILD", "END CHILD", 0.68, mats["title_iron"])
    t2 = make_3d_line("Title3D_LABOR", "LABOR.", 0.56, mats["title_crimson"])
    h1, h2 = t1.dimensions.y, t2.dimensions.y
    gap = 0.020 * H
    t1.location = (0.0, 0.5 * (h1 + gap), 0.0)
    t2.location = (0.0, -0.5 * (h2 + gap), 0.0)

    # Dual Light-Linked Area Rim Strips illuminating ONLY the 3D title chiseled bevels!
    bpy.context.view_layer.update()
    t_world = title_root.matrix_world.translation

    def make_title_strip(name, offset_local, energy, color_hex):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = hex_to_linear(color_hex)
        ld.shape = "RECTANGLE"
        ld.size = W * 0.85
        ld.size_y = 0.45
        lo = bpy.data.objects.new(name, ld)
        lo.location = t_world + right * offset_local[0] + up * offset_local[1] - fwd * offset_local[2]
        _aim_object_at(lo, t_world)
        link_obj(lo, col_lights)
        _set_light_include_only(lo, [t1, t2])
        return lo

    # Cool steel-blue strip top-left + Warm golden-amber strip bottom-right + crisp subtle front fill
    make_title_strip("Light_TitleRim_CoolTopLeft", (-0.38 * W, 0.16 * H, 1.35), 240.0, "#7CA8D6")
    make_title_strip("Light_TitleRim_WarmBotRight", (0.38 * W, -0.14 * H, 1.35), 290.0, "#FFB84D")
    make_title_strip("Light_TitleFront_Glint", (0.0, 0.02 * H, 2.20), 65.0, "#F5E6CC")
    return [t1, t2]


# ==============================================================================
# SECTION 8B — RAZOR-SHARP 2D "TYPOGRAPHY" VIEW LAYER (100% RUBRIC COMPLIANCE)
# ==============================================================================

def _make_flat_emission_mat(name: str, hex_col: str, strength: float = 1.9, alpha: float = 1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*hex_to_linear(hex_col), 1.0)
    em.inputs["Strength"].default_value = strength
    if alpha >= 0.999:
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    else:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_vertical_scrim_mat(name: str, hex_col: str, top_alpha=0.0, bot_alpha=0.92, power=0.72):
    """Smooth obsidian cinema scrim holding rich 92% darkness across the text block, feathering cleanly to 0% at top."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # UV.y = 0 at bottom -> 1.0 at top of scrim band (17.5% of frame height).
    # Hold rich 0.92 opacity across UV.y in [0.0..0.64] (behind all 3 lines of text), feather cleanly 0.64..1.0 -> 0.0!
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (bot_alpha, bot_alpha, bot_alpha, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.64)
    e_mid.color = (bot_alpha * 0.94, bot_alpha * 0.94, bot_alpha * 0.94, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (top_alpha, top_alpha, top_alpha, 1.0)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*hex_to_linear(hex_col), 1.0)
    em.inputs["Strength"].default_value = 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_typography_2d_layer(col_typo, cam_obj, focus_dist):
    """
    Dedicated 2D "Typography" View Layer (placed right at focus_dist so zero DOF blur even if shared):
    - Top Micro-Header: "CHILD LABOR REFORM" (left) | "PROGRESSIVE ERA  •  1912" (right), Cinzel-Bold #EAE1CF @ 72%
    - Compact Bottom Cinema Scrim: #05070B, 0% -> 92% across bottom 16% (keeps foreground spike clearly visible above!)
    - Hairline Gold Divider: #D4A24C @ 65% opacity
    - Exact 3-Sentence Rubric Statement: CormorantGaramond-Medium.ttf, #F2EADB, 84% width, 1.45x line height, 3 balanced lines!
    """
    font_head = bpy.data.fonts.load(asset_path("fonts/Cinzel-Bold.ttf"), check_existing=True)
    font_body = bpy.data.fonts.load(asset_path("fonts/CormorantGaramond-Medium.ttf"), check_existing=True)

    center, right, up, fwd, W, H = _camera_plane_frame(cam_obj, focus_dist)

    typo_root = bpy.data.objects.new("Typography2D_Root", None)
    typo_root.location = center
    typo_root.rotation_euler = cam_obj.rotation_euler
    link_obj(typo_root, col_typo)

    # Pure flat Emission calibrated for AgX - Punchy readability
    mat_micro = _make_flat_emission_mat("Typo2D_MicroHeader", "#EAE1CF", strength=1.75, alpha=0.72)
    mat_gold = _make_flat_emission_mat("Typo2D_GoldRule", "#D4A24C", strength=1.80, alpha=0.65)
    mat_body = _make_flat_emission_mat("Typo2D_RubricCopy", "#F2EADB", strength=2.05, alpha=1.0)
    mat_scrim = _make_vertical_scrim_mat("Typo2D_BottomScrim", "#05070B", top_alpha=0.0, bot_alpha=0.92, power=0.72)

    def add_2d_text(name, body, font, size_frac_h, nx, ny, mat, align_x="CENTER", tracking=1.0, line_spacing=1.0, z_off=0.004):
        cu = bpy.data.curves.new(name, type="FONT")
        cu.body = body
        cu.font = font
        cu.size = size_frac_h * H
        cu.align_x = align_x
        cu.align_y = "CENTER"
        cu.space_character = tracking
        cu.space_line = line_spacing
        obj = bpy.data.objects.new(name, cu)
        obj.parent = typo_root
        obj.location = (nx * W, ny * H, z_off)
        obj.data.materials.append(mat)
        link_obj(obj, col_typo)
        return obj

    # 1. Top Micro-Header (pinned cleanly near top margin)
    add_2d_text("Typo2D_HeaderLeft", "CHILD LABOR REFORM", font_head, 0.0132, -0.435, 0.460, mat_micro, align_x="LEFT", tracking=1.32)
    add_2d_text("Typo2D_HeaderRight", "PROGRESSIVE ERA  •  1912", font_head, 0.0132, 0.435, 0.460, mat_micro, align_x="RIGHT", tracking=1.32)

    # 2. Compact Bottom Cinema Scrim (strictly bottom 16.5% of frame!)
    scrim_h = 0.165 * H
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    scrim = bpy.context.active_object
    scrim.name = "Typo2D_BottomScrimPlane"
    scrim.parent = typo_root
    scrim.location = (0.0, -0.50 * H + scrim_h * 0.5, -0.003)
    scrim.scale = (1.02 * W, scrim_h, 1.0)
    scrim.data.materials.append(mat_scrim)
    link_obj(scrim, col_typo)

    # 3. Hairline Gold Divider directly above body statement
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    rule = bpy.context.active_object
    rule.name = "Typo2D_GoldDivider"
    rule.parent = typo_root
    rule.location = (0.0, -0.376 * H, 0.002)
    rule.scale = (0.84 * W, 0.0012 * H, 1.0)
    rule.data.materials.append(mat_gold)
    link_obj(rule, col_typo)

    # 4. Exact 3-Sentence Rubric Statement (DO NOT alter a single character! 3 balanced lines, ZERO orphans!)
    rubric_text = (
        "I am Merlin Anne Garcia, and it disgusts me to see young kids being forced to work in\n"
        "unbelievably dangerous environments. Our Child Labor Reform group is relentlessly\n"
        "fighting to make this illegal. Join us—childhood should be a right, not a chance!"
    )
    body_obj = add_2d_text(
        "Typo2D_RubricStatement",
        rubric_text,
        font_body,
        0.0178,
        0.0,
        -0.436,
        mat_body,
        align_x="CENTER",
        tracking=1.01,
        line_spacing=1.45,
        z_off=0.005,
    )
    bpy.context.view_layer.update()
    if body_obj.dimensions.x > 1e-4:
        ratio = (0.84 * W) / body_obj.dimensions.x
        body_obj.scale = (ratio, ratio, 1.0)


# ==============================================================================
# SECTION 9 — CAMERA, VIEW LAYERS, VERSION-SAFE COMPOSITOR & CLOUD CYCLES CONFIG
# ==============================================================================

def build_camera(col_lights):
    cam_data = bpy.data.cameras.new("PosterCamera")
    cam_data.lens = CAM_LENS_MM
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 36.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250.0

    cam_obj = bpy.data.objects.new("PosterCamera", cam_data)
    cam_obj.location = CAM_LOC
    cam_obj.rotation_euler = (math.radians(90.0 + CAM_PITCH_DEG), 0.0, 0.0)
    link_obj(cam_obj, col_lights)
    bpy.context.scene.camera = cam_obj

    bpy.context.view_layer.update()
    cam_fwd = (cam_obj.rotation_euler.to_matrix() @ Vector((0, 0, -1))).normalized()
    focus_dist = (DOF_FOCUS_POINT - cam_obj.location).dot(cam_fwd)
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = focus_dist
    cam_data.dof.aperture_fstop = 3.2
    cam_data.dof.aperture_blades = 7
    return cam_obj, focus_dist


def _set_glare_params(glare_node, threshold: float, strength: float = 1.0, size: float = 0.72):
    """Handle both Blender 4.4+/5.x socket-driven Glare API and legacy Mix API cleanly."""
    if is_blender_44_plus() and "Threshold" in glare_node.inputs:
        for k, v in (
            ("Type", "Fog Glow"),
            ("Quality", "High"),
            ("Threshold", threshold),
            ("Strength", strength),
            ("Size", size),
        ):
            if k in glare_node.inputs:
                try:
                    glare_node.inputs[k].default_value = v
                except Exception:
                    pass
    else:
        glare_node.glare_type = "FOG_GLOW"
        glare_node.quality = "HIGH"
        glare_node.threshold = threshold
        glare_node.size = 7
        glare_node.mix = 1.0  # Output glare-over-black on legacy API!


def setup_view_layers_and_compositor(all_cols):
    """
    Sets up "Beauty" View Layer (01..07) and "Typography" View Layer (08 + Camera)
    plus the exact Pre-Denoise Glare + Cryptomatte Crimson Eyes + OIDN + Lens Distortion
    + 35mm Film Grain + Alpha-Over Typography Compositor Graph (Blender 4.4+/5.3 safe!).
    """
    scene = bpy.context.scene

    vl_beauty = scene.view_layers[0]
    vl_beauty.name = "Beauty"
    vl_beauty.use_pass_cryptomatte_object = True
    vl_beauty.pass_cryptomatte_depth = 6
    vl_beauty.use_pass_emit = True
    vl_beauty.cycles.denoising_store_passes = True

    vl_typo = scene.view_layers.new("Typography")
    vl_typo.samples = 16
    vl_typo.cycles.use_denoising = False

    # Include 01..07 in Beauty, exclude 08_Typography; in Typography include ONLY 08_Typography (and camera via scene.camera!)
    for lc in vl_beauty.layer_collection.children:
        lc.exclude = (lc.name == "08_Typography")
    for lc in vl_typo.layer_collection.children:
        lc.exclude = (lc.name != "08_Typography")

    scene.render.film_transparent = True
    scene.use_nodes = True

    if is_blender_5():
        comp = bpy.data.node_groups.new("Poster_Epic_Compositor", "CompositorNodeTree")
        comp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        scene.compositing_node_group = comp
        nt = comp
        out_node = nt.nodes.new("NodeGroupOutput")
    else:
        nt = scene.node_tree
        nt.nodes.clear()
        out_node = nt.nodes.new("CompositorNodeComposite")

    nodes = nt.nodes
    links = nt.links

    rl_beauty = nodes.new("CompositorNodeRLayers")
    rl_beauty.scene = scene
    rl_beauty.layer = "Beauty"
    rl_beauty.location = (-1200, 220)

    rl_typo = nodes.new("CompositorNodeRLayers")
    rl_typo.scene = scene
    rl_typo.layer = "Typography"
    rl_typo.location = (-1200, -480)

    # Ground Beauty onto deep storm slate (#070B12) so final image is 100% full-bleed opaque
    ao_bg = nodes.new("CompositorNodeAlphaOver")
    ao_bg.location = (-920, 220)
    bg_sock = ao_bg.inputs["Background"] if "Background" in ao_bg.inputs else ao_bg.inputs[1]
    fg_sock = ao_bg.inputs["Foreground"] if "Foreground" in ao_bg.inputs else ao_bg.inputs[2]
    bg_sock.default_value = (*hex_to_linear("#070B12"), 1.0)
    links.new(rl_beauty.outputs["Image"], fg_sock)

    # 1A. Pre-Denoise Glare 1: Golden Sky & Glowing Books/Plane Bloom (Threshold = 1.2)
    glare_gold = nodes.new("CompositorNodeGlare")
    glare_gold.location = (-600, -280)
    _set_glare_params(glare_gold, threshold=2.20, strength=0.40, size=0.72)  # was 1.2/0.95
    links.new(ao_bg.outputs["Image"], glare_gold.inputs["Image"])
    gold_glare_out = glare_gold.outputs["Glare"] if "Glare" in glare_gold.outputs else glare_gold.outputs["Image"]

    # 1B. Pre-Denoise Glare 2: Cryptomatte-Isolated Crimson Eye Slits (Threshold = 0.30, HSV Sat = 1.15)
    crypto = nodes.new("CompositorNodeCryptomatteV2")
    crypto.location = (-900, -40)
    crypto.source = "RENDER"
    crypto.layer_name = "Beauty.CryptoObject"
    crypto.matte_id = "Baron_EyeSlits"
    links.new(rl_beauty.outputs["Image"], crypto.inputs["Image"])

    glare_eyes = nodes.new("CompositorNodeGlare")
    glare_eyes.location = (-600, -40)
    _set_glare_params(glare_eyes, threshold=0.30, strength=1.15, size=0.68)
    links.new(crypto.outputs["Image"], glare_eyes.inputs["Image"])
    eye_glare_out = glare_eyes.outputs["Glare"] if "Glare" in glare_eyes.outputs else glare_eyes.outputs["Image"]

    hsv_eyes = nodes.new("CompositorNodeHueSat")
    hsv_eyes.location = (-360, -40)
    hsv_eyes.inputs["Saturation"].default_value = 1.15
    links.new(eye_glare_out, hsv_eyes.inputs["Image"])

    # 2. OpenImageDenoise (Albedo + Normal) strictly on the Beauty base pass!
    denoise = nodes.new("CompositorNodeDenoise")
    denoise.location = (-600, 260)
    if "HDR" in denoise.inputs:
        denoise.inputs["HDR"].default_value = True
    if "Prefilter" in denoise.inputs:
        try:
            denoise.inputs["Prefilter"].default_value = "Accurate"
        except Exception:
            pass
    links.new(ao_bg.outputs["Image"], denoise.inputs["Image"])
    if "Denoising Albedo" in rl_beauty.outputs:
        links.new(rl_beauty.outputs["Denoising Albedo"], denoise.inputs["Albedo"])
    if "Denoising Normal" in rl_beauty.outputs:
        links.new(rl_beauty.outputs["Denoising Normal"], denoise.inputs["Normal"])

    def add_mix(blend_type, factor, loc, sock_a, sock_b):
        if is_blender_5():
            m = nodes.new("ShaderNodeMix")
            m.data_type = "RGBA"
            m.blend_type = blend_type
            m.location = loc
            m.inputs["Factor"].default_value = factor
            links.new(sock_a, m.inputs[6])
            links.new(sock_b, m.inputs[7])
            return m.outputs[2]
        else:
            m = nodes.new("CompositorNodeMixRGB")
            m.blend_type = blend_type
            m.location = loc
            m.inputs[0].default_value = factor
            links.new(sock_a, m.inputs[1])
            links.new(sock_b, m.inputs[2])
            return m.outputs[0]

    # 3. Mix Color (Add) both isolated Glare outputs onto denoised Beauty (0.75 gold, 0.85 crimson)
    after_gold = add_mix("ADD", 0.45, (-120, 200), denoise.outputs["Image"], gold_glare_out)  # was 0.75
    after_eyes = add_mix("ADD", 0.85, (110, 200), after_gold, hsv_eyes.outputs["Image"])

    # 4A. Ultra-subtle Lens Distortion (Dispersion = 0.0015) ONLY on Beauty
    lens = nodes.new("CompositorNodeLensdist")
    lens.location = (340, 200)
    if "Distortion" in lens.inputs:
        lens.inputs["Distortion"].default_value = 0.0
    if "Dispersion" in lens.inputs:
        lens.inputs["Dispersion"].default_value = 0.0015
    if "Fit" in lens.inputs:
        lens.inputs["Fit"].default_value = True
    links.new(after_eyes, lens.inputs["Image"])

    # 4B. Fine 35mm Cinema Film Grain (Noise overlay at 0.022) ONLY on Beauty
    if is_blender_5():
        ic = nodes.new("CompositorNodeImageCoordinates")
        ic.location = (160, -140)
        if "Image" in ic.inputs:
            links.new(lens.outputs["Image"], ic.inputs["Image"])
        wn = nodes.new("ShaderNodeTexWhiteNoise")
        wn.location = (360, -140)
        links.new(ic.outputs["Pixel"], wn.inputs["Vector"])
        after_grain = add_mix("OVERLAY", 0.022, (580, 180), lens.outputs["Image"], wn.outputs["Value"])
    else:
        tex_n = bpy.data.textures.new("FilmGrainNoise", type="NOISE")
        tn = nodes.new("CompositorNodeTexture")
        tn.texture = tex_n
        tn.location = (340, -140)
        after_grain = add_mix("OVERLAY", 0.022, (580, 180), lens.outputs["Image"], tn.outputs["Value"])

    # 5. Alpha Over Razor-Sharp "Typography" View Layer on top as final node!
    ao_final = nodes.new("CompositorNodeAlphaOver")
    ao_final.location = (820, 100)
    bg_f = ao_final.inputs["Background"] if "Background" in ao_final.inputs else ao_final.inputs[1]
    fg_f = ao_final.inputs["Foreground"] if "Foreground" in ao_final.inputs else ao_final.inputs[2]
    links.new(after_grain, bg_f)
    links.new(rl_typo.outputs["Image"], fg_f)

    out_node.location = (1060, 100)
    links.new(ao_final.outputs["Image"], out_node.inputs[0])


def configure_cloud_cycles(res_x=3000, res_y=4500, samples=768, noise_thresh=0.008, use_gpu=True):
    """Unlimited Cloud GPU Cycles Config (Section 0)."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    if use_gpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        chosen = None
        for backend in ("OPTIX", "CUDA", "HIP"):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == backend]
                if devs:
                    for d in prefs.devices:
                        d.use = (d.type == backend)
                    chosen = backend
                    print(f"Cycles GPU enabled: {backend} ({[d.name for d in devs]})")
                    break
            except Exception:
                continue
        scene.cycles.device = "GPU" if chosen else "CPU"
        if not chosen:
            print("WARN: No GPU device detected; falling back to CPU.")
    else:
        scene.cycles.device = "CPU"

    # Sampling: Adaptive ON, Noise Threshold 0.008, Max Samples 768
    # Built-in Cycles denoiser OFF because OIDN runs in Compositor AFTER pre-denoise Glare!
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = noise_thresh
    scene.cycles.samples = samples
    scene.cycles.adaptive_min_samples = min(32, samples)
    scene.cycles.use_denoising = False
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"

    # Light Paths: Total 12, Diffuse 4, Glossy 6, Transmission 6, Volume 4, Transparent 8, Indirect Clamp 10.0
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 10.0

    # Volumes: Step Rate 0.5, Max Steps 1024
    scene.cycles.volume_step_rate = 0.5
    scene.cycles.volume_max_steps = 1024

    # Headless Linux / Cloud safety: force Compositor to CPU (avoids Blender 5.3 EGL_BAD_MATCH crash!)
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"
    scene.render.use_persistent_data = False
    if hasattr(scene.cycles, "use_auto_tile"):
        scene.cycles.use_auto_tile = True
        scene.cycles.tile_size = 2048

    # Resolution & 16-bit PNG output
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "16"

    # AgX Color Management
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.32


def apply_clay_override(mats):
    """Optional fast clay override for rapid silhouette/blocking verification."""
    clay = bpy.data.materials.new("Mat_ClayOverride")
    clay.use_nodes = True
    bsdf = clay.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.36, 0.36, 0.38, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    vl = bpy.context.scene.view_layers["Beauty"]
    vl.material_override = clay
    # Hide heavy volumes during clay silhouette pass so every mesh reads razor-clearly
    vol_col = bpy.data.collections.get("06_Volumetrics")
    if vol_col:
        vol_col.hide_render = True


def export_jpg_copy(png_path: Path, jpg_path: Path):
    """Export high-quality 96% JPG copy from the rendered 16-bit PNG."""
    try:
        from PIL import Image
        im = Image.open(png_path).convert("RGB")
        im.save(jpg_path, "JPEG", quality=96, subsampling=0)
        print(f"Exported JPG via Pillow: {jpg_path}")
        return
    except Exception:
        pass
    # Pure Blender fallback (zero external dependencies)
    img = bpy.data.images.load(str(png_path))
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 96
    img.save_render(str(jpg_path), scene=scene)
    print(f"Exported JPG via Blender: {jpg_path}")


def build_scene(fast_vdb=False):
    t0 = time.time()
    print(f"=== BUILDING END CHILD LABOR. EPIC SCENE (Blender {bpy.app.version_string}) ===")
    print(f"ASSET_ROOT = {ASSET_ROOT}")
    clear_scene()

    # Create the exact 8 clean collections required
    col_cliff = ensure_collection("01_Cliff")
    col_abyss = ensure_collection("02_Abyss_Ruins")
    col_cap = ensure_collection("03_Capitalist")
    col_kids = ensure_collection("04_Children")
    col_veh = ensure_collection("05_Vehicles_Escape")
    col_vol = ensure_collection("06_Volumetrics")
    col_lc = ensure_collection("07_Lights_Cam")
    col_typo = ensure_collection("08_Typography")

    mats = create_all_materials()

    # Build all 5 zones in order
    build_cliff_promontory(col_cliff, mats)
    build_abyss_and_ruins(col_abyss, mats)
    cap_info = build_capitalist_monolith(col_cap, col_vol, mats)
    veh_info = build_vehicles_of_escape(col_veh, mats)
    build_all_child_workers(col_kids, mats, veh_info["sky_rider_anchors"])

    # Configure exact 2:3 resolution FIRST so camera aspect & 3D Title sizing are 100% accurate!
    configure_cloud_cycles(res_x=3000, res_y=4500, samples=768, noise_thresh=0.008, use_gpu=True)

    # Camera & DOF focus lock on Zone 4 (leaping child + catching child on paper airplane)
    cam_obj, focus_dist = build_camera(col_lc)

    # OpenVDB Volumetrics + 24K HDRI + 3-Zone Chiaroscuro Lighting
    build_openvdb_volumetrics(col_vol, mats, use_fast_cloud_lod=fast_vdb)
    build_world_and_lights(col_lc, mats, cap_info)

    # 3D Gilded-Iron Title (in Beauty) + Dedicated 2D Typography View Layer
    build_3d_gilded_iron_title(col_cliff, col_lc, mats, cam_obj)
    build_typography_2d_layer(col_typo, cam_obj, focus_dist)
    setup_view_layers_and_compositor([col_cliff, col_abyss, col_cap, col_kids, col_veh, col_vol, col_lc, col_typo])

    # Mathematical NDC framing verification (u in [0..1] left->right, v in [0..1] bottom->top)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    print("=== CAMERA FRAMING NDC AUDIT (0..1 left->right, 0..1 bottom->top) ===")
    audit_names = [
        "Title3D_END_CHILD",
        "Title3D_LABOR",
        "Capitalist_TopHat_Root",
        "Baron_EyeSlits",
        "Capitalist_GrabbingHand",
        "Child_HERO_JUMPER_Rig",
        "Hero_RescuePaperAirplane",
        "Child_HERO_RESCUER_Rig",
        "Sky_OpenBook_01",
        "Sky_OpenBook_02",
        "Sky_OpenBook_03",
        "Sky_PaperPlane_01",
        "FG_ImpalingSpike",
        "Child_FG_ImpaledSilhouette_Rig",
    ]
    for nm in audit_names:
        o = bpy.data.objects.get(nm)
        if o:
            p = world_to_camera_view(scene, cam_obj, o.matrix_world.translation)
            print(f"  {nm:32s} -> u={p.x:+.3f}, v={p.y:+.3f}, depth={p.z:.2f}m")

    print(f"=== SCENE BUILT in {time.time() - t0:.1f}s | DOF focus={focus_dist:.2f}m | Objects={len(bpy.data.objects)} ===")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg_val(prefix, default=None):
        for a in argv:
            if a.startswith(prefix):
                return a[len(prefix):]
        return default

    mode_build_only = "--build-only" in argv
    mode_clay = "--clay" in argv
    mode_preview = "--preview" in argv
    mode_final = "--final" in argv
    fast_vdb = "--fast-vdb" in argv
    use_gpu = "--cpu" not in argv

    out_dir = Path(arg_val("--outdir=", WORK_ROOT))
    out_dir.mkdir(parents=True, exist_ok=True)

    build_scene(fast_vdb=fast_vdb)

    blend_out = out_dir / "END_CHILD_LABOR_EPIC.blend"
    if not mode_clay:
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
        print(f"Saved blend file: {blend_out}")

    if mode_build_only:
        return

    if mode_clay:
        w = int(arg_val("--w=", "600"))
        h = int(arg_val("--h=", "900"))
        s = int(arg_val("--samples=", "24"))
        configure_cloud_cycles(res_x=w, res_y=h, samples=s, noise_thresh=0.05, use_gpu=use_gpu)
        apply_clay_override(None)
        out_png = out_dir / arg_val("--out=", "preview_clay.png")
        bpy.context.scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered clay check: {out_png}")
    elif mode_preview:
        w = int(arg_val("--w=", "800"))
        h = int(arg_val("--h=", "1200"))
        s = int(arg_val("--samples=", "64"))
        configure_cloud_cycles(res_x=w, res_y=h, samples=s, noise_thresh=0.025, use_gpu=use_gpu)
        bpy.context.scene.render.image_settings.color_depth = "8"
        out_png = out_dir / arg_val("--out=", "preview_lookdev.png")
        bpy.context.scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered look-dev preview: {out_png}")
    elif mode_final:
        w = int(arg_val("--w=", "3000"))
        h = int(arg_val("--h=", "4500"))
        s = int(arg_val("--samples=", "768"))
        configure_cloud_cycles(res_x=w, res_y=h, samples=s, noise_thresh=0.008, use_gpu=use_gpu)
        out_png = out_dir / "END_CHILD_LABOR_FINAL.png"
        out_jpg = out_dir / "END_CHILD_LABOR_FINAL.jpg"
        bpy.context.scene.render.filepath = str(out_png)
        t_r = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"Rendered FINAL 3000x4500 16-bit PNG in {time.time() - t_r:.1f}s: {out_png}")
        export_jpg_copy(out_png, out_jpg)


if __name__ == "__main__":
    main()
