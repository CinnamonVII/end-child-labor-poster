"""
epic_materials.py — Feature-film 8K PBR shader library (OpenGL normals ONLY,
Non-Color data maps, Cycles Displacement & Bump, AgX-calibrated crimson eyes,
1909 McGuffey SSS parchment, OpenVDB volumetric shaders, gilded-iron 3D title).
"""
import math
import sys
import bpy
import numpy as np
from epic_config import asset_path, hex_to_linear

_IMAGE_CACHE = {}


def load_img(rel_path: str, colorspace: str = "sRGB"):
    """Load an image once via strict disk-hygiene asset_path and cache it (half-float EXRs for 50% VRAM savings!)."""
    key = (rel_path, colorspace)
    if key in _IMAGE_CACHE and _IMAGE_CACHE[key].name in bpy.data.images:
        return _IMAGE_CACHE[key]
    full = asset_path(rel_path)
    img = bpy.data.images.load(full, check_existing=True)
    # Cinema standard 16-bit half-float for OpenEXRs cuts 24K/8K EXR RAM & VRAM by 50% with zero visual loss!
    if full.lower().endswith(".exr") and hasattr(img, "use_half_precision"):
        try:
            img.use_half_precision = True
        except Exception:
            pass
    if full.lower().endswith(".exr") and hasattr(img, "use_half_float"):
        try:
            img.use_half_float = True
        except Exception:
            pass
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        # Fallback for Blender color space aliases
        if colorspace == "Linear Rec.709":
            for alt in ("Linear", "Raw", "Non-Color"):
                try:
                    img.colorspace_settings.name = alt
                    break
                except Exception:
                    pass
    # Preview renders on small GPU runtimes get OOM-killed by the full 8K texture set.
    # 2K is indistinguishable at 600x900 and cuts image RAM ~16x. Final renders keep 8K.
    if "--preview" in sys.argv or "--clay" in sys.argv:
        try:
            if max(img.size) > 2048:
                img.scale(2048, 2048)
        except Exception as exc:
            print(f"WARN preview texture downscale failed for {rel_path}: {exc}")
    _IMAGE_CACHE[key] = img
    return img


def _new_mat(name: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (550, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _add_mapping(nt, scale=(1.0, 1.0, 1.0), coord_type="UV", loc=(-1100, 0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (loc[0] - 220, loc[1])
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = loc
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs[coord_type], mp.inputs["Vector"])
    return tc, mp


def _tex(nt, rel_path: str, colorspace: str, vec_socket, loc, box_proj=False):
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = load_img(rel_path, colorspace)
    node.location = loc
    if box_proj:
        node.projection = "BOX"
        node.projection_blend = 0.25
    nt.links.new(vec_socket, node.inputs["Vector"])
    return node


def _mix_rgba(nt, blend_type="MIX", factor=0.5, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = blend_type
    n.clamp_factor = True
    n.inputs["Factor"].default_value = factor
    n.location = loc
    return n


def _set_bsdf_input(bsdf, names, value):
    if isinstance(names, str):
        names = (names,)
    for nm in names:
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = value
            return bsdf.inputs[nm]
    return None


def _get_bsdf_input(bsdf, names):
    if isinstance(names, str):
        names = (names,)
    for nm in names:
        if nm in bsdf.inputs:
            return bsdf.inputs[nm]
    return None


# ==============================================================================
# 1. CLIFF & ROCK SHADERS (SOOT-BLACKENED INDUSTRIAL SHALE, MICRO-DISPLACEMENT)
# ==============================================================================

def _set_disp_method(mat, method: str = "BOTH"):
    if hasattr(mat, "displacement_method"):
        mat.displacement_method = method
    elif hasattr(mat, "cycles") and hasattr(mat.cycles, "displacement_method"):
        mat.cycles.displacement_method = method


def make_soot_cliff_material(name="Mat_SootCliff", rock_set="Rock035", scale=3.5, disp_scale=0.14):
    """
    Blends Rock035 / Rock026 / Gravel022 8K-PNG with Cycles Ambient Occlusion +
    Z-height soot/coal dirt gradients so the cliff reads as blackened industrial shale.
    """
    mat, nt, bsdf, out = _new_mat(name)
    _set_disp_method(mat, "BOTH")

    tc, mp = _add_mapping(nt, (scale, scale, scale), coord_type="Object", loc=(-1100, 0))
    prefix = f"ambientcg/{rock_set}_8K-PNG/{rock_set}_8K-PNG"

    t_col = _tex(nt, f"{prefix}_Color.png", "sRGB", mp.outputs["Vector"], (-780, 340), box_proj=True)
    t_ao = _tex(nt, f"{prefix}_AmbientOcclusion.png", "Non-Color", mp.outputs["Vector"], (-780, 120), box_proj=True)
    t_rough = _tex(nt, f"{prefix}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-780, -100), box_proj=True)
    t_nor = _tex(nt, f"{prefix}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-780, -320), box_proj=True)
    t_disp = _tex(nt, f"{prefix}_Displacement.png", "Non-Color", mp.outputs["Vector"], (-780, -540), box_proj=True)

    # Blend in secondary rock detail (Rock026 or Gravel022) via macro world noise
    sec_set = "Rock026" if rock_set == "Rock035" else "Gravel022"
    sec_prefix = f"ambientcg/{sec_set}_8K-PNG/{sec_set}_8K-PNG"
    t_col2 = _tex(nt, f"{sec_prefix}_Color.png", "sRGB", mp.outputs["Vector"], (-780, 580), box_proj=True)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-780, 780)
    noise.inputs["Scale"].default_value = 0.65
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_rocks = _mix_rgba(nt, "MIX", 0.5, (-420, 420))
    nt.links.new(noise.outputs["Fac"], mix_rocks.inputs["Factor"])
    nt.links.new(t_col.outputs["Color"], mix_rocks.inputs[6])
    nt.links.new(t_col2.outputs["Color"], mix_rocks.inputs[7])

    # Multiply baked AO
    mul_ao = _mix_rgba(nt, "MULTIPLY", 0.85, (-200, 360))
    nt.links.new(mix_rocks.outputs[2], mul_ao.inputs[6])
    nt.links.new(t_ao.outputs["Color"], mul_ao.inputs[7])

    # Darken to industrial soot-choked shale via Hue/Sat
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.location = (0, 360)
    hsv.inputs["Saturation"].default_value = 0.42
    hsv.inputs["Value"].default_value = 0.14
    nt.links.new(mul_ao.outputs[2], hsv.inputs["Color"])

    # Cycles live Ambient Occlusion crevice soot darkening + Z-height chasm soot mask
    live_ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    live_ao.samples = 8
    live_ao.inputs["Distance"].default_value = 1.6
    live_ao.location = (-200, 620)
    nt.links.new(hsv.outputs["Color"], live_ao.inputs["Color"])

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (20, 620)
    ao_ramp.color_ramp.elements[0].position = 0.18
    ao_ramp.color_ramp.elements[0].color = (0.012, 0.013, 0.015, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.85
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(live_ao.outputs["AO"], ao_ramp.inputs["Fac"])

    soot_mul = _mix_rgba(nt, "MULTIPLY", 0.90, (240, 360))
    nt.links.new(hsv.outputs["Color"], soot_mul.inputs[6])
    nt.links.new(ao_ramp.outputs["Color"], soot_mul.inputs[7])
    nt.links.new(soot_mul.outputs[2], bsdf.inputs["Base Color"])

    # Roughness slightly gritty & matte (0.68 - 0.94)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (180, -80)
    mr.inputs["To Min"].default_value = 0.66
    mr.inputs["To Max"].default_value = 0.94
    nt.links.new(t_rough.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (220, -280)
    nmap.inputs["Strength"].default_value = 1.15
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.location = (550, -340)
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = disp_scale
    nt.links.new(t_disp.outputs["Color"], disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])

    return mat


def darken_imported_cliff_materials(objs, soot_strength=0.16, extra_rock="Rock035"):
    """
    Inject soot-blackened coal-shale darkening + live Cycles AO crevices + 8K Rock035 micro-bump
    directly into imported Poly Haven glTF cliff materials so they keep their 8K UV detail
    while reading as soot-choked industrial shale instead of sunny coastal limestone.
    """
    seen = set()
    micro_nor_img = load_img(f"ambientcg/{extra_rock}_8K-PNG/{extra_rock}_8K-PNG_NormalGL.png", "Non-Color")
    for obj in objs:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes or mat.name in seen:
                continue
            seen.add(mat.name)
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            # Darken Base Color with HSV + live AO soot + Z-gradient
            bc = bsdf.inputs["Base Color"]
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (bsdf.location.x - 420, bsdf.location.y + 220)
            hsv.inputs["Saturation"].default_value = 0.40
            hsv.inputs["Value"].default_value = soot_strength
            if bc.is_linked:
                src = bc.links[0].from_socket
                nt.links.remove(bc.links[0])
                nt.links.new(src, hsv.inputs["Color"])
            else:
                hsv.inputs["Color"].default_value = bc.default_value

            ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao.samples = 8
            ao.inputs["Distance"].default_value = 2.2
            ao.location = (bsdf.location.x - 420, bsdf.location.y + 440)

            geom = nt.nodes.new("ShaderNodeNewGeometry")
            geom.location = (bsdf.location.x - 680, bsdf.location.y + 520)
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            sep.location = (bsdf.location.x - 500, bsdf.location.y + 520)
            nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

            z_mr = nt.nodes.new("ShaderNodeMapRange")
            z_mr.location = (bsdf.location.x - 320, bsdf.location.y + 540)
            z_mr.inputs["From Min"].default_value = -2.0
            z_mr.inputs["From Max"].default_value = 6.0
            z_mr.inputs["To Min"].default_value = 0.35
            z_mr.inputs["To Max"].default_value = 1.0
            nt.links.new(sep.outputs["Z"], z_mr.inputs["Value"])

            mul_mask = nt.nodes.new("ShaderNodeMath")
            mul_mask.operation = "MULTIPLY"
            mul_mask.location = (bsdf.location.x - 160, bsdf.location.y + 440)
            nt.links.new(ao.outputs["AO"], mul_mask.inputs[0])
            nt.links.new(z_mr.outputs["Result"], mul_mask.inputs[1])

            soot_mix = _mix_rgba(nt, "MULTIPLY", 0.92, (bsdf.location.x - 180, bsdf.location.y + 220))
            nt.links.new(hsv.outputs["Color"], soot_mix.inputs[6])
            nt.links.new(mul_mask.outputs["Value"], soot_mix.inputs[7])
            nt.links.new(soot_mix.outputs[2], bc)

            # Layer fine Rock035 bump for crisp micro-detail up close
            tc = nt.nodes.new("ShaderNodeTexCoord")
            tc.location = (bsdf.location.x - 700, bsdf.location.y - 360)
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
            mp.location = (bsdf.location.x - 540, bsdf.location.y - 360)
            nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = micro_nor_img
            tn.projection = "BOX"
            tn.projection_blend = 0.25
            tn.location = (bsdf.location.x - 340, bsdf.location.y - 360)
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.28
            bump.inputs["Distance"].default_value = 0.05
            bump.location = (bsdf.location.x - 140, bsdf.location.y - 260)
            nt.links.new(tn.outputs["Color"], bump.inputs["Height"])
            if bsdf.inputs["Normal"].is_linked:
                prev_n = bsdf.inputs["Normal"].links[0].from_socket
                nt.links.remove(bsdf.inputs["Normal"].links[0])
                nt.links.new(prev_n, bump.inputs["Normal"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            _set_bsdf_input(bsdf, "Roughness", 0.86)


# ==============================================================================
# 2. ABYSS GROUND, RUINS & MASTER RUSTED STEEL SHADERS
# ==============================================================================

def make_abyss_floor_material():
    """
    Blends Ground037 (ash/soot/dust), Concrete031 (pulverized concrete), and
    polyhaven concrete_debris 8K EXR with Cycles Displacement & Bump.
    """
    mat, nt, bsdf, out = _new_mat("Mat_AbyssAshFloor")
    _set_disp_method(mat, "BOTH")

    tc, mp = _add_mapping(nt, (6.0, 6.0, 6.0), coord_type="UV", loc=(-1200, 0))
    g_pre = "ambientcg/Ground037_8K-PNG/Ground037_8K-PNG"
    c_pre = "ambientcg/Concrete031_8K-PNG/Concrete031_8K-PNG"
    d_pre = "polyhaven/textures/concrete_debris/concrete_debris"

    g_col = _tex(nt, f"{g_pre}_Color.png", "sRGB", mp.outputs["Vector"], (-880, 460))
    g_nor = _tex(nt, f"{g_pre}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-880, 220))
    g_rgh = _tex(nt, f"{g_pre}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-880, 0))
    g_dsp = _tex(nt, f"{g_pre}_Displacement.png", "Non-Color", mp.outputs["Vector"], (-880, -220))

    c_col = _tex(nt, f"{c_pre}_Color.png", "sRGB", mp.outputs["Vector"], (-880, 720))
    d_col = _tex(nt, f"{d_pre}_diff_8k.exr", "Linear Rec.709", mp.outputs["Vector"], (-880, -480))
    d_dsp = _tex(nt, f"{d_pre}_disp_8k.exr", "Non-Color", mp.outputs["Vector"], (-880, -700))

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.2
    n1.inputs["Detail"].default_value = 5.0
    n1.location = (-560, 760)
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 1.8
    n2.inputs["Detail"].default_value = 4.0
    n2.location = (-560, -560)
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix1 = _mix_rgba(nt, "MIX", 0.5, (-440, 480))
    nt.links.new(n1.outputs["Fac"], mix1.inputs["Factor"])
    nt.links.new(g_col.outputs["Color"], mix1.inputs[6])
    nt.links.new(c_col.outputs["Color"], mix1.inputs[7])

    mix2 = _mix_rgba(nt, "MIX", 0.5, (-220, 440))
    nt.links.new(n2.outputs["Fac"], mix2.inputs["Factor"])
    nt.links.new(mix1.outputs[2], mix2.inputs[6])
    nt.links.new(d_col.outputs["Color"], mix2.inputs[7])

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.35
    hsv.inputs["Value"].default_value = 0.16
    hsv.location = (60, 420)
    nt.links.new(mix2.outputs[2], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.78
    mr.inputs["To Max"].default_value = 0.96
    mr.location = (120, 40)
    nt.links.new(g_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.1
    nmap.location = (180, -180)
    nt.links.new(g_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    disp_mix = nt.nodes.new("ShaderNodeMix")
    disp_mix.data_type = "FLOAT"
    disp_mix.inputs["Factor"].default_value = 0.45
    disp_mix.location = (220, -440)
    nt.links.new(g_dsp.outputs["Color"], disp_mix.inputs[2])
    nt.links.new(d_dsp.outputs["Color"], disp_mix.inputs[3])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.5
    disp.inputs["Scale"].default_value = 0.24
    disp.location = (550, -340)
    nt.links.new(disp_mix.outputs[0], disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    return mat


def make_factory_ruin_brick_material():
    """Soot-blackened brick ruin shader using Poly Haven brick_wall_001 8K EXR."""
    mat, nt, bsdf, out = _new_mat("Mat_FactoryBrickRuin")
    tc, mp = _add_mapping(nt, (1.2, 1.2, 1.2), coord_type="Object", loc=(-1000, 0))
    pre = "polyhaven/textures/brick_wall_001/brick_wall_001"
    t_col = _tex(nt, f"{pre}_diffuse_8k.exr", "Linear Rec.709", mp.outputs["Vector"], (-680, 300), box_proj=True)
    t_rgh = _tex(nt, f"{pre}_rough_8k.exr", "Non-Color", mp.outputs["Vector"], (-680, 40), box_proj=True)
    t_nor = _tex(nt, f"{pre}_nor_gl_8k.exr", "Non-Color", mp.outputs["Vector"], (-680, -220), box_proj=True)

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.35
    hsv.inputs["Value"].default_value = 0.14
    hsv.location = (-220, 280)
    nt.links.new(t_col.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (100, -180)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_master_rusted_steel_material(name="Mat_RustedSteel", spike_tip_stain=False):
    """
    Combines Metal034 8K-PNG with Poly Haven rusty_metal_03 8K EXR driven by
    AO crevice masks so exposed edges gleam coldly while crevices flake with rust.
    Optional subtle Goya-style dark grime/rust-crimson wet sheen near spike tip.
    """
    mat, nt, bsdf, out = _new_mat(name)
    _set_disp_method(mat, "BUMP")

    tc, mp = _add_mapping(nt, (2.2, 2.2, 2.2), coord_type="Object", loc=(-1200, 0))
    m_pre = "ambientcg/Metal034_8K-PNG/Metal034_8K-PNG"
    r_pre = "polyhaven/textures/rusty_metal_03/rusty_metal_03"

    m_col = _tex(nt, f"{m_pre}_Color.png", "sRGB", mp.outputs["Vector"], (-880, 480), box_proj=True)
    m_rgh = _tex(nt, f"{m_pre}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-880, 240), box_proj=True)
    m_met = _tex(nt, f"{m_pre}_Metalness.png", "Non-Color", mp.outputs["Vector"], (-880, 20), box_proj=True)
    m_nor = _tex(nt, f"{m_pre}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-880, -220), box_proj=True)

    r_col = _tex(nt, f"{r_pre}_diff_8k.exr", "Linear Rec.709", mp.outputs["Vector"], (-880, -480), box_proj=True)
    r_rgh = _tex(nt, f"{r_pre}_rough_8k.exr", "Non-Color", mp.outputs["Vector"], (-880, -700), box_proj=True)
    r_nor = _tex(nt, f"{r_pre}_nor_gl_8k.exr", "Non-Color", mp.outputs["Vector"], (-880, -920), box_proj=True)

    # AO crevice mask: low AO (crevices) -> flaking rust; high AO (exposed edges) -> cold metal
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.35
    ao.location = (-520, 720)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 720)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])

    mix_col = _mix_rgba(nt, "MIX", 0.5, (-80, 380))
    nt.links.new(ramp.outputs["Color"], mix_col.inputs["Factor"])
    nt.links.new(r_col.outputs["Color"], mix_col.inputs[6])
    nt.links.new(m_col.outputs["Color"], mix_col.inputs[7])

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.65
    hsv.inputs["Value"].default_value = 0.30
    hsv.location = (120, 380)
    nt.links.new(mix_col.outputs[2], hsv.inputs["Color"])

    mix_rgh = nt.nodes.new("ShaderNodeMix")
    mix_rgh.data_type = "FLOAT"
    mix_rgh.location = (120, 120)
    nt.links.new(ramp.outputs["Color"], mix_rgh.inputs["Factor"])
    nt.links.new(r_rgh.outputs["Color"], mix_rgh.inputs[2])
    nt.links.new(m_rgh.outputs["Color"], mix_rgh.inputs[3])

    # Metallic: high on exposed edges, lower in rust crevices
    mul_met = nt.nodes.new("ShaderNodeMath")
    mul_met.operation = "MULTIPLY"
    mul_met.location = (120, -60)
    nt.links.new(m_met.outputs["Color"], mul_met.inputs[0])
    nt.links.new(ramp.outputs["Color"], mul_met.inputs[1])

    if spike_tip_stain:
        # Subtle dark weathered rust-crimson staining (#1A0303 -> #080101) with wet low-roughness sheen near upper spike tip
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-440, 960)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

        sn = nt.nodes.new("ShaderNodeTexNoise")
        sn.inputs["Scale"].default_value = 14.0
        sn.inputs["Detail"].default_value = 8.0
        sn.location = (-440, 1140)
        nt.links.new(tc.outputs["Object"], sn.inputs["Vector"])

        stain_ramp = nt.nodes.new("ShaderNodeValToRGB")
        stain_ramp.location = (-200, 1140)
        stain_ramp.color_ramp.elements[0].position = 0.25
        stain_ramp.color_ramp.elements[0].color = (*hex_to_linear("#260101"), 1.0)
        stain_ramp.color_ramp.elements[1].position = 0.68
        stain_ramp.color_ramp.elements[1].color = (*hex_to_linear("#6E0404"), 1.0)
        nt.links.new(sn.outputs["Fac"], stain_ramp.inputs["Fac"])

        tip_mask = nt.nodes.new("ShaderNodeMapRange")
        tip_mask.inputs["From Min"].default_value = 0.45
        tip_mask.inputs["From Max"].default_value = 0.88
        tip_mask.inputs["To Min"].default_value = 0.0
        tip_mask.inputs["To Max"].default_value = 0.92
        tip_mask.location = (-200, 940)
        nt.links.new(sep.outputs["Z"], tip_mask.inputs["Value"])

        col_stain = _mix_rgba(nt, "MIX", 0.5, (320, 420))
        nt.links.new(tip_mask.outputs["Result"], col_stain.inputs["Factor"])
        nt.links.new(hsv.outputs["Color"], col_stain.inputs[6])
        nt.links.new(stain_ramp.outputs["Color"], col_stain.inputs[7])
        nt.links.new(col_stain.outputs[2], bsdf.inputs["Base Color"])

        rgh_wet = nt.nodes.new("ShaderNodeMix")
        rgh_wet.data_type = "FLOAT"
        rgh_wet.inputs[3].default_value = 0.22
        rgh_wet.location = (320, 120)
        nt.links.new(tip_mask.outputs["Result"], rgh_wet.inputs["Factor"])
        nt.links.new(mix_rgh.outputs[0], rgh_wet.inputs[2])
        nt.links.new(rgh_wet.outputs[0], bsdf.inputs["Roughness"])
    else:
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(mix_rgh.outputs[0], bsdf.inputs["Roughness"])

    nt.links.new(mul_met.outputs["Value"], bsdf.inputs["Metallic"])

    mix_nor = _mix_rgba(nt, "MIX", 0.5, (40, -340))
    nt.links.new(ramp.outputs["Color"], mix_nor.inputs["Factor"])
    nt.links.new(r_nor.outputs["Color"], mix_nor.inputs[6])
    nt.links.new(m_nor.outputs["Color"], mix_nor.inputs[7])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.05
    nmap.location = (280, -340)
    nt.links.new(mix_nor.outputs[2], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ==============================================================================
# 3. CAPITALIST WARDROBE, LUXURY GLINTS & AGX-CALIBRATED CRIMSON EYES
# ==============================================================================

def make_capitalist_overcoat_material():
    """
    Composite robber-baron overcoat — a true procedural STEEL + COAL + MONEY + DIRT mix:
      * Riveted boiler-steel & rusted plate base across chest, shoulders, back and cape.
      * Torn 1912 greenback bills plastered over the steel in irregular islands
        (never a full money wallpaper — bare steel & seams stay visible between bills).
      * Caked earth/mud climbing the lower skirt, hem and cuffs.
      * Anthracite coal soot packed into the shoulders, spine and deep seams.
    The mix reads from every camera angle, including the back/cape.
    """
    mat, nt, bsdf, out = _new_mat("Mat_CapitalistWool")

    # ---- coordinate spaces (Object coords stay glued to coat/cape as it deforms) ----
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1640, 0)

    def _map(scale, loc):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = scale
        mp.location = loc
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        return mp

    mp_steel = _map((2.6, 2.6, 2.6), (-1440, 560))
    mp_bill = _map((1.85, 1.85, 2.55), (-1440, 300))
    mp_dirt = _map((3.2, 3.2, 3.2), (-1440, 20))
    mp_paper = _map((7.0, 7.0, 7.0), (-1440, -260))

    # ---- PBR texture set ----
    m_pre = "ambientcg/Metal034_8K-PNG/Metal034_8K-PNG"
    r_pre = "polyhaven/textures/rusty_metal_03/rusty_metal_03"
    g_pre = "ambientcg/Ground037_8K-PNG/Ground037_8K-PNG"
    p_pre = "ambientcg/Paper003_8K-PNG/Paper003_8K-PNG"

    m_col = _tex(nt, f"{m_pre}_Color.png", "sRGB", mp_steel.outputs["Vector"], (-1160, 660), box_proj=True)
    m_rgh = _tex(nt, f"{m_pre}_Roughness.png", "Non-Color", mp_steel.outputs["Vector"], (-1160, 440), box_proj=True)
    m_nor = _tex(nt, f"{m_pre}_NormalGL.png", "Non-Color", mp_steel.outputs["Vector"], (-1160, 220), box_proj=True)
    r_col = _tex(nt, f"{r_pre}_diff_8k.exr", "Linear Rec.709", mp_steel.outputs["Vector"], (-1160, 0), box_proj=True)

    g_col = _tex(nt, f"{g_pre}_Color.png", "sRGB", mp_dirt.outputs["Vector"], (-1160, -220), box_proj=True)
    g_rgh = _tex(nt, f"{g_pre}_Roughness.png", "Non-Color", mp_dirt.outputs["Vector"], (-1160, -440), box_proj=True)
    g_nor = _tex(nt, f"{g_pre}_NormalGL.png", "Non-Color", mp_dirt.outputs["Vector"], (-1160, -660), box_proj=True)

    p_col = _tex(nt, f"{p_pre}_Color.png", "sRGB", mp_paper.outputs["Vector"], (-900, -260), box_proj=True)
    p_nor = _tex(nt, f"{p_pre}_NormalGL.png", "Non-Color", mp_paper.outputs["Vector"], (-900, -480), box_proj=True)

    b_node = nt.nodes.new("ShaderNodeTexImage")
    b_node.image = _build_1912_banknote_image()
    b_node.projection = "BOX"
    b_node.projection_blend = 0.18
    b_node.extension = "REPEAT"
    b_node.location = (-1160, 880)
    nt.links.new(mp_bill.outputs["Vector"], b_node.inputs["Vector"])

    # ---- masks ----
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1440, 820)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Height only *biases* each material; it never owns a whole zone.
    # Every surface gets steel + coal + banknote + dirt mixed together.
    z_up = nt.nodes.new("ShaderNodeMapRange")
    z_up.inputs["From Min"].default_value = 0.12
    z_up.inputs["From Max"].default_value = 0.62
    z_up.inputs["To Min"].default_value = 0.0
    z_up.inputs["To Max"].default_value = 1.0
    z_up.location = (-1200, 820)
    nt.links.new(sep.outputs["Z"], z_up.inputs["Value"])

    z_bill_bias = nt.nodes.new("ShaderNodeMapRange")
    z_bill_bias.inputs["To Min"].default_value = 0.55
    z_bill_bias.inputs["To Max"].default_value = 1.0
    z_bill_bias.location = (-960, 820)
    nt.links.new(z_up.outputs["Result"], z_bill_bias.inputs["Value"])

    z_dirt_bias = nt.nodes.new("ShaderNodeMapRange")
    z_dirt_bias.inputs["To Min"].default_value = 0.25
    z_dirt_bias.inputs["To Max"].default_value = 0.75
    z_dirt_bias.location = (-1200, 700)
    nt.links.new(sep.outputs["Z"], z_dirt_bias.inputs["Value"])

    # Broad noise cells -> irregular plastered bill islands (~35-40% of the upper coat).
    patch_noise = nt.nodes.new("ShaderNodeTexNoise")
    patch_noise.inputs["Scale"].default_value = 3.4
    patch_noise.inputs["Detail"].default_value = 7.0
    patch_noise.inputs["Roughness"].default_value = 0.62
    patch_noise.location = (-1200, 1040)
    nt.links.new(tc.outputs["Object"], patch_noise.inputs["Vector"])

    patch_ramp = nt.nodes.new("ShaderNodeValToRGB")
    patch_ramp.location = (-980, 1040)
    patch_ramp.color_ramp.elements[0].position = 0.51
    patch_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    patch_ramp.color_ramp.elements[1].position = 0.59
    patch_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    # Ragged torn edges: high-frequency noise perturbs the island threshold.
    tear_noise = nt.nodes.new("ShaderNodeTexNoise")
    tear_noise.inputs["Scale"].default_value = 9.0
    tear_noise.inputs["Detail"].default_value = 5.0
    tear_noise.location = (-1200, 1240)
    nt.links.new(tc.outputs["Object"], tear_noise.inputs["Vector"])

    patch_mix_a = nt.nodes.new("ShaderNodeMath")
    patch_mix_a.operation = "MULTIPLY"
    patch_mix_a.inputs[1].default_value = 0.72
    patch_mix_a.location = (-1180, 1120)
    nt.links.new(patch_noise.outputs["Fac"], patch_mix_a.inputs[0])

    patch_mix_b = nt.nodes.new("ShaderNodeMath")
    patch_mix_b.operation = "MULTIPLY"
    patch_mix_b.inputs[1].default_value = 0.28
    patch_mix_b.location = (-1180, 1240)
    nt.links.new(tear_noise.outputs["Fac"], patch_mix_b.inputs[0])

    patch_mix = nt.nodes.new("ShaderNodeMath")
    patch_mix.operation = "ADD"
    patch_mix.location = (-1020, 1180)
    nt.links.new(patch_mix_a.outputs["Value"], patch_mix.inputs[0])
    nt.links.new(patch_mix_b.outputs["Value"], patch_mix.inputs[1])
    nt.links.new(patch_mix.outputs["Value"], patch_ramp.inputs["Fac"])

    money_mask_a = nt.nodes.new("ShaderNodeMath")
    money_mask_a.operation = "MULTIPLY"
    money_mask_a.location = (-740, 1040)
    nt.links.new(patch_ramp.outputs["Color"], money_mask_a.inputs[0])
    nt.links.new(z_bill_bias.outputs["Result"], money_mask_a.inputs[1])

    money_mask = money_mask_a

    # Mud climbs the lower coat; noise breaks the boundary into splashes.
    dirt_noise = nt.nodes.new("ShaderNodeTexNoise")
    dirt_noise.inputs["Scale"].default_value = 3.2
    dirt_noise.inputs["Detail"].default_value = 6.0
    dirt_noise.location = (-1200, 620)
    nt.links.new(tc.outputs["Object"], dirt_noise.inputs["Vector"])

    dirt_add = nt.nodes.new("ShaderNodeMath")
    dirt_add.operation = "MULTIPLY_ADD"
    dirt_add.inputs[1].default_value = 0.75
    dirt_add.location = (-980, 620)
    nt.links.new(dirt_noise.outputs["Fac"], dirt_add.inputs[0])
    nt.links.new(z_dirt_bias.outputs["Result"], dirt_add.inputs[2])

    dirt_mask = nt.nodes.new("ShaderNodeMapRange")
    dirt_mask.inputs["From Min"].default_value = 0.45
    dirt_mask.inputs["From Max"].default_value = 0.95
    dirt_mask.inputs["To Min"].default_value = 1.0
    dirt_mask.inputs["To Max"].default_value = 0.0
    dirt_mask.location = (-740, 620)
    nt.links.new(dirt_add.outputs["Value"], dirt_mask.inputs["Value"])

    # Coal soot packed into shoulders, spine & seams; stronger on the back (+Y).
    soot_noise = nt.nodes.new("ShaderNodeTexNoise")
    soot_noise.inputs["Scale"].default_value = 4.6
    soot_noise.inputs["Detail"].default_value = 8.0
    soot_noise.inputs["Roughness"].default_value = 0.68
    soot_noise.location = (-1200, 400)
    nt.links.new(tc.outputs["Object"], soot_noise.inputs["Vector"])

    soot_ramp = nt.nodes.new("ShaderNodeValToRGB")
    soot_ramp.location = (-980, 400)
    soot_ramp.color_ramp.elements[0].position = 0.48
    soot_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    soot_ramp.color_ramp.elements[1].position = 0.58
    soot_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(soot_noise.outputs["Fac"], soot_ramp.inputs["Fac"])

    back_fac = nt.nodes.new("ShaderNodeMapRange")
    back_fac.inputs["From Min"].default_value = -0.15
    back_fac.inputs["From Max"].default_value = 0.55
    back_fac.inputs["To Min"].default_value = 0.78
    back_fac.inputs["To Max"].default_value = 1.0
    back_fac.location = (-1200, 200)
    nt.links.new(sep.outputs["Y"], back_fac.inputs["Value"])

    soot_mask_a = nt.nodes.new("ShaderNodeMath")
    soot_mask_a.operation = "MULTIPLY"
    soot_mask_a.location = (-740, 400)
    nt.links.new(soot_ramp.outputs["Color"], soot_mask_a.inputs[0])
    nt.links.new(back_fac.outputs["Result"], soot_mask_a.inputs[1])

    soot_mask = nt.nodes.new("ShaderNodeMath")
    soot_mask.operation = "MULTIPLY"
    soot_mask.inputs[1].default_value = 0.86
    soot_mask.location = (-540, 400)
    nt.links.new(soot_mask_a.outputs["Value"], soot_mask.inputs[0])

    # ---- colors ----
    steel_mix = _mix_rgba(nt, "MIX", 0.38, (-900, 560))
    nt.links.new(m_col.outputs["Color"], steel_mix.inputs[6])
    nt.links.new(r_col.outputs["Color"], steel_mix.inputs[7])

    # Dark oxidized boiler steel — the coat must read iron/soot first, money second.
    steel_hsv = nt.nodes.new("ShaderNodeHueSaturation")
    steel_hsv.inputs["Saturation"].default_value = 0.62
    steel_hsv.inputs["Value"].default_value = 0.22
    steel_hsv.location = (-680, 560)
    nt.links.new(steel_mix.outputs[2], steel_hsv.inputs["Color"])

    money_mul = _mix_rgba(nt, "MULTIPLY", 0.82, (-900, 840))
    nt.links.new(b_node.outputs["Color"], money_mul.inputs[6])
    nt.links.new(p_col.outputs["Color"], money_mul.inputs[7])
    # Age the banknotes to dirty olive-sepia so they never glow like fresh paper.
    money_age = _mix_rgba(nt, "MULTIPLY", 0.72, (-700, 840))
    nt.links.new(money_mul.outputs[2], money_age.inputs[6])
    money_age.inputs[7].default_value = (*hex_to_linear("#93824F"), 1.0)

    dirt_tint = _mix_rgba(nt, "MULTIPLY", 0.90, (-900, 300))
    nt.links.new(g_col.outputs["Color"], dirt_tint.inputs[6])
    dirt_tint.inputs[7].default_value = (*hex_to_linear("#6E4B2F"), 1.0)

    coal_col = nt.nodes.new("ShaderNodeRGB")
    coal_col.outputs[0].default_value = (*hex_to_linear("#0A0B0D"), 1.0)
    coal_col.location = (-900, 80)

    col_money = _mix_rgba(nt, "MIX", 0.5, (-420, 640))
    nt.links.new(money_mask.outputs["Value"], col_money.inputs["Factor"])
    nt.links.new(steel_hsv.outputs["Color"], col_money.inputs[6])
    nt.links.new(money_age.outputs[2], col_money.inputs[7])

    col_dirt = _mix_rgba(nt, "MIX", 0.5, (-200, 640))
    nt.links.new(dirt_mask.outputs["Result"], col_dirt.inputs["Factor"])
    nt.links.new(col_money.outputs[2], col_dirt.inputs[6])
    nt.links.new(dirt_tint.outputs[2], col_dirt.inputs[7])

    col_final = _mix_rgba(nt, "MIX", 0.5, (20, 640))
    nt.links.new(soot_mask.outputs["Value"], col_final.inputs["Factor"])
    nt.links.new(col_dirt.outputs[2], col_final.inputs[6])
    nt.links.new(coal_col.outputs[0], col_final.inputs[7])
    nt.links.new(col_final.outputs[2], bsdf.inputs["Base Color"])

    # ---- metallic / roughness per material zone ----
    met_money = nt.nodes.new("ShaderNodeMix")
    met_money.data_type = "FLOAT"
    met_money.inputs[2].default_value = 0.68
    met_money.inputs[3].default_value = 0.02
    met_money.location = (-420, 400)
    nt.links.new(money_mask.outputs["Value"], met_money.inputs["Factor"])

    met_dirt = nt.nodes.new("ShaderNodeMix")
    met_dirt.data_type = "FLOAT"
    met_dirt.inputs[3].default_value = 0.0
    met_dirt.location = (-200, 400)
    nt.links.new(dirt_mask.outputs["Result"], met_dirt.inputs["Factor"])
    nt.links.new(met_money.outputs[0], met_dirt.inputs[2])

    met_final = nt.nodes.new("ShaderNodeMix")
    met_final.data_type = "FLOAT"
    met_final.inputs[3].default_value = 0.12
    met_final.location = (20, 400)
    nt.links.new(soot_mask.outputs["Value"], met_final.inputs["Factor"])
    nt.links.new(met_dirt.outputs[0], met_final.inputs[2])
    nt.links.new(met_final.outputs[0], bsdf.inputs["Metallic"])

    steel_rgh = nt.nodes.new("ShaderNodeMapRange")
    steel_rgh.inputs["To Min"].default_value = 0.36
    steel_rgh.inputs["To Max"].default_value = 0.58
    steel_rgh.location = (-680, 240)
    nt.links.new(m_rgh.outputs["Color"], steel_rgh.inputs["Value"])

    rgh_money = nt.nodes.new("ShaderNodeMix")
    rgh_money.data_type = "FLOAT"
    rgh_money.inputs[3].default_value = 0.64
    rgh_money.location = (-420, 220)
    nt.links.new(money_mask.outputs["Value"], rgh_money.inputs["Factor"])
    nt.links.new(steel_rgh.outputs["Result"], rgh_money.inputs[2])

    rgh_dirt = nt.nodes.new("ShaderNodeMix")
    rgh_dirt.data_type = "FLOAT"
    rgh_dirt.inputs[3].default_value = 0.92
    rgh_dirt.location = (-200, 220)
    nt.links.new(dirt_mask.outputs["Result"], rgh_dirt.inputs["Factor"])
    nt.links.new(rgh_money.outputs[0], rgh_dirt.inputs[2])

    rgh_final = nt.nodes.new("ShaderNodeMix")
    rgh_final.data_type = "FLOAT"
    rgh_final.inputs[3].default_value = 0.30
    rgh_final.location = (20, 220)
    nt.links.new(soot_mask.outputs["Value"], rgh_final.inputs["Factor"])
    nt.links.new(rgh_dirt.outputs[0], rgh_final.inputs[2])
    nt.links.new(rgh_final.outputs[0], bsdf.inputs["Roughness"])

    # ---- normals: steel plates -> torn paper bills -> mud ----
    nor_money = _mix_rgba(nt, "MIX", 0.5, (-420, -20))
    nt.links.new(money_mask.outputs["Value"], nor_money.inputs["Factor"])
    nt.links.new(m_nor.outputs["Color"], nor_money.inputs[6])
    nt.links.new(p_nor.outputs["Color"], nor_money.inputs[7])

    nor_dirt = _mix_rgba(nt, "MIX", 0.5, (-200, -20))
    nt.links.new(dirt_mask.outputs["Result"], nor_dirt.inputs["Factor"])
    nt.links.new(nor_money.outputs[2], nor_dirt.inputs[6])
    nt.links.new(g_nor.outputs["Color"], nor_dirt.inputs[7])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.05
    nmap.location = (140, -20)
    nt.links.new(nor_dirt.outputs[2], nmap.inputs["Color"])

    # Crisp riveted plate seams / torn bill edges catching the furnace rim light.
    seam = nt.nodes.new("ShaderNodeTexVoronoi")
    seam.feature = "DISTANCE_TO_EDGE"
    seam.inputs["Scale"].default_value = 4.2
    seam.inputs["Randomness"].default_value = 0.18
    seam.location = (-420, -280)
    nt.links.new(tc.outputs["Object"], seam.inputs["Vector"])

    seam_ramp = nt.nodes.new("ShaderNodeValToRGB")
    seam_ramp.location = (-200, -280)
    seam_ramp.color_ramp.elements[0].position = 0.0
    seam_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    seam_ramp.color_ramp.elements[1].position = 0.055
    seam_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(seam.outputs["Distance"], seam_ramp.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.02
    bump.location = (160, -280)
    nt.links.new(seam_ramp.outputs["Color"], bump.inputs["Height"])
    nt.links.new(nmap.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), 0.18)
    _set_bsdf_input(bsdf, "Sheen Roughness", 0.62)
    return mat


def make_capitalist_steel_material():
    """Dark forged boiler-iron industrial steel for armor chestplate, hat crown, and iron claws."""
    mat, nt, bsdf, _ = _new_mat("Mat_CapitalistSteel")
    tc, mp = _add_mapping(nt, (3.2, 3.2, 3.2), coord_type="Object", loc=(-1000, 0))
    m_pre = "ambientcg/Metal034_8K-PNG/Metal034_8K-PNG"
    m_col = _tex(nt, f"{m_pre}_Color.png", "sRGB", mp.outputs["Vector"], (-660, 320), box_proj=True)
    m_rgh = _tex(nt, f"{m_pre}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-660, 60), box_proj=True)
    m_nor = _tex(nt, f"{m_pre}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-660, -200), box_proj=True)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.30
    ao.location = (-360, 520)

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.14
    hsv.inputs["Value"].default_value = 0.24
    hsv.location = (-280, 320)
    nt.links.new(m_col.outputs["Color"], hsv.inputs["Color"])

    ao_mul = _mix_rgba(nt, "MULTIPLY", 0.88, (40, 340))
    nt.links.new(hsv.outputs["Color"], ao_mul.inputs[6])
    nt.links.new(ao.outputs["AO"], ao_mul.inputs[7])
    nt.links.new(ao_mul.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.90
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.26
    mr.inputs["To Max"].default_value = 0.48
    mr.location = (40, 60)
    nt.links.new(m_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.05
    nmap.location = (80, -200)
    nt.links.new(m_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_capitalist_coal_material():
    """Jagged glossy anthracite coal chunks with crisp specular facets & deep smoldering seams."""
    mat, nt, bsdf, _ = _new_mat("Mat_CapitalistCoal")
    tc, mp = _add_mapping(nt, (5.5, 5.5, 5.5), coord_type="Object", loc=(-1000, 0))
    r_nor = _tex(nt, "ambientcg/Rock035_8K-PNG/Rock035_8K-PNG_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-640, -180), box_proj=True)
    r_rgh = _tex(nt, "ambientcg/Rock035_8K-PNG/Rock035_8K-PNG_Roughness.png", "Non-Color", mp.outputs["Vector"], (-640, 60), box_proj=True)

    # Obsidian-anthracite coal with sharp faceted glare
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 9.0
    vor.location = (-640, 340)
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.024, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.14
    _set_bsdf_input(bsdf, "Specular IOR Level", 0.85)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.10
    mr.inputs["To Max"].default_value = 0.30
    mr.location = (-120, 60)
    nt.links.new(r_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Glowing furnace ember fissures inside tight anthracite fractures
    ember_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ember_ramp.location = (-260, 340)
    ember_ramp.color_ramp.elements[0].position = 0.0
    ember_ramp.color_ramp.elements[0].color = (*hex_to_linear("#FF3A06"), 1.0)
    ember_ramp.color_ramp.elements[1].position = 0.078
    ember_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], ember_ramp.inputs["Fac"])
    _set_bsdf_input(bsdf, "Emission Color", (1.0, 0.14, 0.012, 1.0))
    em_str = _get_bsdf_input(bsdf, "Emission Strength")
    if em_str is not None:
        # Multiply by ember_ramp luminance via Color->Float implicit link or ValToRGB alpha/color
        mul_em = nt.nodes.new("ShaderNodeMath")
        mul_em.operation = "MULTIPLY"
        mul_em.inputs[1].default_value = 5.4
        mul_em.location = (120, 340)
        em_bw = nt.nodes.new("ShaderNodeRGBToBW")
        em_bw.location = (-40, 340)
        nt.links.new(ember_ramp.outputs["Color"], em_bw.inputs["Color"])
        nt.links.new(em_bw.outputs["Val"], mul_em.inputs[0])
        nt.links.new(mul_em.outputs["Value"], em_str)

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.45
    nmap.location = (-120, -180)
    nt.links.new(r_nor.outputs["Color"], nmap.inputs["Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.03
    bump.location = (180, -180)
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(nmap.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_1912_banknote_image():
    """Synthesize a crisp 512x256 1912 US greenback dollar bill RGBA texture cleanly in memory."""
    name = "Banknote_1912_Tex"
    if name in bpy.data.images:
        return bpy.data.images[name]
    w, h = 512, 256
    yy, xx = np.mgrid[0:h, 0:w]
    u = xx / float(w - 1)
    v = yy / float(h - 1)

    # Classic US Greenback mint-olive banknote paper base (stays unmistakably green under AgX!)
    img = np.zeros((h, w, 4), dtype=np.float32)
    img[..., 0] = 0.38
    img[..., 1] = 0.54
    img[..., 2] = 0.34
    img[..., 3] = 1.0

    # Deep greenback currency ink (#133B1E)
    ink = np.zeros((h, w), dtype=np.float32)
    # Outer and inner engraved borders + lathe guilloche sine waves
    border = ((u < 0.045) | (u > 0.955) | (v < 0.08) | (v > 0.92))
    outer_frame = (((u >= 0.055) & (u <= 0.945) & ((v <= 0.115) | (v >= 0.885)))
                   | ((v >= 0.09) & (v <= 0.91) & ((u <= 0.072) | (u >= 0.928))))
    guilloche = (np.sin(u * 190.0) * np.sin(v * 95.0)) > 0.35
    ink[border & guilloche] = 1.0
    ink[outer_frame] = 1.0

    # Fine engraving horizontal bank lines across bill body
    fine_lines = ((yy % 4 == 0) & (u > 0.08) & (u < 0.92) & (v > 0.13) & (v < 0.87))
    ink[fine_lines] = np.maximum(ink[fine_lines], 0.32)

    # Center oval portrait vignette
    ov_r = ((u - 0.50) / 0.145) ** 2 + ((v - 0.50) / 0.31) ** 2
    ink[(ov_r > 0.84) & (ov_r < 1.05)] = 1.0
    ink[(ov_r <= 0.84) & ((xx + yy) % 3 == 0)] = np.maximum(ink[(ov_r <= 0.84) & ((xx + yy) % 3 == 0)], 0.55)
    # Stylized bust silhouette inside oval
    head_r = ((u - 0.50) / 0.055) ** 2 + ((v - 0.56) / 0.12) ** 2
    sh_r = ((u - 0.50) / 0.105) ** 2 + ((v - 0.30) / 0.14) ** 2
    ink[(head_r < 1.0) | ((sh_r < 1.0) & (v < 0.44))] = np.maximum(ink[(head_r < 1.0) | ((sh_r < 1.0) & (v < 0.44))], 0.88)

    # Treasury seal circle on right + bold '$' symbol patterns in four corners & right side
    seal_r = ((u - 0.77) / 0.075) ** 2 + ((v - 0.48) / 0.15) ** 2
    seal_mask = (seal_r > 0.62) & (seal_r < 1.05)

    def _stamp_dollar(cx, cy, sx=0.05, sy=0.14):
        du = (u - cx) / sx
        dv = (v - cy) / sy
        box = (np.abs(du) < 1.05) & (np.abs(dv) < 1.05)
        bar = (np.abs(du) < 0.14) & (np.abs(dv) < 0.95)
        top_c = ((du ** 2 + (dv - 0.35) ** 2) < 0.55) & ((du ** 2 + (dv - 0.35) ** 2) > 0.18) & ((dv > 0.35) | (du < 0.0))
        bot_c = ((du ** 2 + (dv + 0.35) ** 2) < 0.55) & ((du ** 2 + (dv + 0.35) ** 2) > 0.18) & ((dv < -0.35) | (du > 0.0))
        mid = (np.abs(dv - du * 0.45) < 0.16) & (np.abs(du) < 0.48)
        return box & (bar | top_c | bot_c | mid)

    for (cx, cy) in ((0.14, 0.24), (0.86, 0.24), (0.14, 0.76), (0.86, 0.76), (0.24, 0.50)):
        ink[_stamp_dollar(cx, cy)] = 1.0

    # Composite currency green ink + gold treasury seal onto crisp paper
    ink_col = np.array([0.075, 0.23, 0.105], dtype=np.float32)
    img[..., :3] = img[..., :3] * (1.0 - ink[..., None]) + ink_col * ink[..., None]
    img[seal_mask, :3] = np.array([0.82, 0.62, 0.16], dtype=np.float32)

    # Mild dirty soot vignette near outer edges
    vig = np.clip(((u - 0.5) ** 2 * 1.6 + (v - 0.5) ** 2 * 1.4), 0.0, 0.42)
    img[..., :3] *= (1.0 - vig[..., None])

    tex_img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    tex_img.pixels.foreach_set(img.ravel())
    try:
        tex_img.pack()
    except Exception:
        pass
    return tex_img


def make_capitalist_dollar_material():
    """1912 crinkled greenback banknotes using packed Banknote_1912_Tex + Paper003 fiber & normal."""
    mat, nt, bsdf, _ = _new_mat("Mat_CapitalistMoney")
    tc, mp = _add_mapping(nt, (1.0, 1.0, 1.0), coord_type="UV", loc=(-1000, 0))
    tc_f, mp_f = _add_mapping(nt, (2.2, 2.2, 2.2), coord_type="UV", loc=(-1000, -320))

    p_pre = "ambientcg/Paper003_8K-PNG/Paper003_8K-PNG"
    p_col = _tex(nt, f"{p_pre}_Color.png", "sRGB", mp_f.outputs["Vector"], (-660, 40))
    p_rgh = _tex(nt, f"{p_pre}_Roughness.png", "Non-Color", mp_f.outputs["Vector"], (-660, -200))
    p_nor = _tex(nt, f"{p_pre}_NormalGL.png", "Non-Color", mp_f.outputs["Vector"], (-660, -440))

    b_node = nt.nodes.new("ShaderNodeTexImage")
    b_node.image = _build_1912_banknote_image()
    b_node.extension = "REPEAT"
    b_node.location = (-660, 320)
    nt.links.new(mp.outputs["Vector"], b_node.inputs["Vector"])

    # Multiply crisp banknote ink onto crumpled paper grain
    ink_mul = _mix_rgba(nt, "MULTIPLY", 0.90, (-240, 220))
    nt.links.new(b_node.outputs["Color"], ink_mul.inputs[6])
    nt.links.new(p_col.outputs["Color"], ink_mul.inputs[7])
    nt.links.new(ink_mul.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.56
    mr.inputs["To Max"].default_value = 0.84
    mr.location = (20, -140)
    nt.links.new(p_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    _set_bsdf_input(bsdf, "Subsurface Weight", 0.15)
    _set_bsdf_input(bsdf, "Subsurface Radius", (0.7, 0.9, 0.5))
    _set_bsdf_input(bsdf, "Subsurface Scale", 0.02)

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.65
    nmap.location = (60, -420)
    nt.links.new(p_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_capitalist_gold_coin_material():
    """Minted 1912 double-eagle gold coin currency encrusted across chest, belt, and cuffs."""
    mat, nt, bsdf, _ = _new_mat("Mat_CapitalistGoldCoin")
    tc, mp = _add_mapping(nt, (8.0, 8.0, 8.0), coord_type="Object", loc=(-880, 0))
    m_nor = _tex(nt, "ambientcg/Metal034_8K-PNG/Metal034_8K-PNG_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-520, -160), box_proj=True)
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear("#E2B44C"), 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.22
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.45
    nmap.location = (-80, -160)
    nt.links.new(m_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_capitalist_dirt_material():
    """Thick caked industrial earth, soil, and soot mud clods clinging to limbs and hems."""
    mat, nt, bsdf, _ = _new_mat("Mat_CapitalistDirt")
    tc, mp = _add_mapping(nt, (4.5, 4.5, 4.5), coord_type="Object", loc=(-960, 0))
    g_pre = "ambientcg/Ground037_8K-PNG/Ground037_8K-PNG"
    g_col = _tex(nt, f"{g_pre}_Color.png", "sRGB", mp.outputs["Vector"], (-620, 280), box_proj=True)
    g_rgh = _tex(nt, f"{g_pre}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-620, 40), box_proj=True)
    g_nor = _tex(nt, f"{g_pre}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-620, -220), box_proj=True)

    tint = _mix_rgba(nt, "MULTIPLY", 0.92, (-180, 260))
    nt.links.new(g_col.outputs["Color"], tint.inputs[6])
    tint.inputs[7].default_value = (*hex_to_linear("#8E6440"), 1.0)
    nt.links.new(tint.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.86
    mr.inputs["To Max"].default_value = 0.98
    mr.location = (-120, 40)
    nt.links.new(g_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.60
    nmap.location = (-80, -220)
    nt.links.new(g_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_capitalist_iron_skin_material():
    """Forged riveted gunmetal iron & caked dirt head/claw-hands for the industrial baron."""
    mat, nt, bsdf, _ = _new_mat("Mat_CapitalistSkin")
    tc, mp = _add_mapping(nt, (4.2, 4.2, 4.2), coord_type="Object", loc=(-1000, 0))
    m_pre = "ambientcg/Metal034_8K-PNG/Metal034_8K-PNG"
    g_pre = "ambientcg/Ground037_8K-PNG/Ground037_8K-PNG"

    m_col = _tex(nt, f"{m_pre}_Color.png", "sRGB", mp.outputs["Vector"], (-660, 320), box_proj=True)
    m_rgh = _tex(nt, f"{m_pre}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-660, 60), box_proj=True)
    m_nor = _tex(nt, f"{m_pre}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-660, -200), box_proj=True)
    g_col = _tex(nt, f"{g_pre}_Color.png", "sRGB", mp.outputs["Vector"], (-660, -460), box_proj=True)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.28
    ao.location = (-440, 560)

    dirt_mask = nt.nodes.new("ShaderNodeMapRange")
    dirt_mask.inputs["From Min"].default_value = 0.28
    dirt_mask.inputs["From Max"].default_value = 0.78
    dirt_mask.inputs["To Min"].default_value = 1.0
    dirt_mask.inputs["To Max"].default_value = 0.12
    dirt_mask.location = (-200, 560)
    nt.links.new(ao.outputs["AO"], dirt_mask.inputs["Value"])

    steel_hsv = nt.nodes.new("ShaderNodeHueSaturation")
    steel_hsv.inputs["Saturation"].default_value = 0.18
    steel_hsv.inputs["Value"].default_value = 0.62
    steel_hsv.location = (-240, 320)
    nt.links.new(m_col.outputs["Color"], steel_hsv.inputs["Color"])

    dirt_tint = _mix_rgba(nt, "MULTIPLY", 0.90, (-240, 120))
    nt.links.new(g_col.outputs["Color"], dirt_tint.inputs[6])
    dirt_tint.inputs[7].default_value = (*hex_to_linear("#5E442D"), 1.0)

    col_mix = _mix_rgba(nt, "MIX", 0.5, (120, 320))
    nt.links.new(dirt_mask.outputs["Result"], col_mix.inputs["Factor"])
    nt.links.new(steel_hsv.outputs["Color"], col_mix.inputs[6])
    nt.links.new(dirt_tint.outputs[2], col_mix.inputs[7])
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    met_mix = nt.nodes.new("ShaderNodeMix")
    met_mix.data_type = "FLOAT"
    met_mix.inputs[2].default_value = 0.92
    met_mix.inputs[3].default_value = 0.08
    met_mix.location = (160, 120)
    nt.links.new(dirt_mask.outputs["Result"], met_mix.inputs["Factor"])
    nt.links.new(met_mix.outputs[0], bsdf.inputs["Metallic"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.24
    mr.inputs["To Max"].default_value = 0.58
    mr.location = (80, -40)
    nt.links.new(m_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.15
    nmap.location = (120, -240)
    nt.links.new(m_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_tophat_silk_material(name="Mat_TopHatSilk", color_hex="#0C0D10", roughness=0.36):
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear(color_hex), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    _set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), 0.55)
    _set_bsdf_input(bsdf, "Sheen Roughness", 0.35)
    return mat


def make_tarnished_brass_material():
    """Tarnished brass-gold (#C99D4A, Metallic 0.96, Roughness 0.22) with Metal034 micro-bump."""
    mat, nt, bsdf, _ = _new_mat("Mat_TarnishedBrass")
    tc, mp = _add_mapping(nt, (6.0, 6.0, 6.0), coord_type="Object", loc=(-900, 0))
    m_pre = "ambientcg/Metal034_8K-PNG/Metal034_8K-PNG"
    t_rgh = _tex(nt, f"{m_pre}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-560, 60), box_proj=True)
    t_nor = _tex(nt, f"{m_pre}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-560, -200), box_proj=True)

    bsdf.inputs["Base Color"].default_value = (*hex_to_linear("#C99D4A"), 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.16
    mr.inputs["To Max"].default_value = 0.30
    mr.location = (-120, 60)
    nt.links.new(t_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.32
    nmap.location = (-80, -200)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_void_face_shell_material():
    """Matte-black light-absorbing shell under the capitalist's top hat brim."""
    mat, nt, bsdf, _ = _new_mat("Mat_CapitalistFaceVoid")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.004, 0.004, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.0)
    return mat


def make_agx_crimson_eyes_material():
    """
    CRITICAL AGX LIGHT-PATH SPLIT:
    - Camera Ray (1): Emission (1.0, 0.008, 0.004), Strength = 5.5 -> piercing blood-crimson slits!
    - Indirect/Bounce Ray (0): Emission (1.0, 0.015, 0.006), Strength = 18.0 -> casts eerie red glow on brow/brim!
    """
    mat = bpy.data.materials.new("Mat_BaronCrimsonEyes")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-240, 260)

    em_bounce = nt.nodes.new("ShaderNodeEmission")
    em_bounce.location = (0, 100)
    em_bounce.inputs["Color"].default_value = (1.0, 0.012, 0.004, 1.0)
    em_bounce.inputs["Strength"].default_value = 22.0

    em_cam = nt.nodes.new("ShaderNodeEmission")
    em_cam.location = (0, -120)
    em_cam.inputs["Color"].default_value = (1.0, 0.006, 0.002, 1.0)
    em_cam.inputs["Strength"].default_value = 8.5

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (320, 40)
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(em_bounce.outputs["Emission"], mix.inputs[1])
    nt.links.new(em_cam.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_brim_crimson_haze_material():
    """
    Subtle feathered crimson eye aura: Principled Volume (Density 0.12, Anisotropy 0.55)
    multiplied by tight spherical radial falloff [0.15..0.48 -> 1.0..0.0, Clamp].
    """
    mat = bpy.data.materials.new("Mat_CrimsonBrimHaze")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.location = (360, 0)
    pv.inputs["Color"].default_value = (0.65, 0.02, 0.01, 1.0)
    pv.inputs["Anisotropy"].default_value = 0.55
    pv.inputs["Emission Color"].default_value = (0.95, 0.015, 0.005, 1.0)
    pv.inputs["Emission Strength"].default_value = 0.045

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-560, 0)
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    vlen.location = (-340, 0)
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.15
    mr.inputs["From Max"].default_value = 0.48
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    mr.location = (-120, 0)
    nt.links.new(vlen.outputs["Value"], mr.inputs["Value"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.12
    mul.location = (120, 0)
    nt.links.new(mr.outputs["Result"], mul.inputs[0])

    nt.links.new(mul.outputs["Value"], pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_cigar_ember_material():
    mat = bpy.data.materials.new("Mat_CigarEmber")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.07, 0.01, 1.0)
    em.inputs["Strength"].default_value = 4.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ==============================================================================
# 4. CHILD WORKER MATERIALS (WOOL COATS, BOOTS, GRIMY SOOT SKIN, HAIR)
# ==============================================================================

def make_child_wool_material(name: str, tint_hex: str, roughness: float = 0.91):
    """Crisp 1912 period wool/linen: visible weave, soot wear, and mud caked up the lower body."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc, mp = _add_mapping(nt, (13.0, 13.0, 13.0), coord_type="Object", loc=(-1160, 0))
    # Fabric051 is a bright tartan plaid — wrong for 1912 ragged wool.
    # The resolved herringbone wool is a neutral fine weave that takes tint naturally.
    w_pre = "polyhaven/textures/poly_wool_herringbone/poly_wool_herringbone"
    t_col = _tex(nt, f"{w_pre}_diff_8k.exr", "Linear Rec.709", mp.outputs["Vector"], (-860, 320), box_proj=True)
    t_nor = _tex(nt, f"{w_pre}_nor_gl_8k.exr", "Non-Color", mp.outputs["Vector"], (-860, -120), box_proj=True)

    # The herringbone diffuse is dark grey (~0.2 linear). Multiplying it with an
    # already-dark tint crushed the albedo to near-black, so white sheen won and
    # every child read as a grey mannequin. Blend a little weave into the tint instead.
    tint = _mix_rgba(nt, "MIX", 0.24, (-600, 320))
    nt.links.new(t_col.outputs["Color"], tint.inputs[6])
    tint.inputs[7].default_value = (*hex_to_linear(tint_hex), 1.0)

    # Natural fiber wear variation (warm dust, not black disease blotches).
    gn = nt.nodes.new("ShaderNodeTexNoise")
    gn.inputs["Scale"].default_value = 3.4
    gn.inputs["Detail"].default_value = 5.0
    gn.location = (-860, 540)
    nt.links.new(tc.outputs["Object"], gn.inputs["Vector"])

    grime = _mix_rgba(nt, "MIX", 0.20, (-600, 540))
    nt.links.new(gn.outputs["Fac"], grime.inputs["Factor"])
    nt.links.new(tint.outputs[2], grime.inputs[6])
    grime.inputs[7].default_value = (0.075, 0.062, 0.050, 1.0)

    # Mud/dust climbing trousers, skirt and cuffs (Generated Z of the body shell).
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1160, -420)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    dirt_noise = nt.nodes.new("ShaderNodeTexNoise")
    dirt_noise.inputs["Scale"].default_value = 4.0
    dirt_noise.inputs["Detail"].default_value = 6.0
    dirt_noise.location = (-860, -420)
    nt.links.new(tc.outputs["Object"], dirt_noise.inputs["Vector"])

    dirt_add = nt.nodes.new("ShaderNodeMath")
    dirt_add.operation = "MULTIPLY_ADD"
    dirt_add.inputs[1].default_value = 0.28
    dirt_add.location = (-620, -420)
    nt.links.new(dirt_noise.outputs["Fac"], dirt_add.inputs[0])
    nt.links.new(sep.outputs["Z"], dirt_add.inputs[2])

    dirt_mask = nt.nodes.new("ShaderNodeMapRange")
    dirt_mask.inputs["From Min"].default_value = 0.14
    dirt_mask.inputs["From Max"].default_value = 0.48
    dirt_mask.inputs["To Min"].default_value = 1.0
    dirt_mask.inputs["To Max"].default_value = 0.0
    dirt_mask.location = (-380, -420)
    nt.links.new(dirt_add.outputs["Value"], dirt_mask.inputs["Value"])

    dirt_col = nt.nodes.new("ShaderNodeRGB")
    dirt_col.outputs[0].default_value = (*hex_to_linear("#4A3422"), 1.0)
    dirt_col.location = (-620, -620)

    col_dirt = _mix_rgba(nt, "MIX", 0.5, (-140, 540))
    nt.links.new(dirt_mask.outputs["Result"], col_dirt.inputs["Factor"])
    nt.links.new(grime.outputs[2], col_dirt.inputs[6])
    nt.links.new(dirt_col.outputs[0], col_dirt.inputs[7])
    nt.links.new(col_dirt.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    _set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), 0.24)
    _set_bsdf_input(bsdf, "Sheen Roughness", 0.78)
    _set_bsdf_input(bsdf, "Specular IOR Level", 0.12)

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85
    nmap.location = (100, -180)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_worn_leather_material(name="Mat_WornLeather", tint_hex="#3A281D", tex_id="Leather026"):
    mat, nt, bsdf, _ = _new_mat(name)
    tc, mp = _add_mapping(nt, (5.0, 5.0, 5.0), coord_type="Object", loc=(-1000, 0))
    pre = f"ambientcg/{tex_id}_8K-PNG/{tex_id}_8K-PNG"
    t_col = _tex(nt, f"{pre}_Color.png", "sRGB", mp.outputs["Vector"], (-660, 260), box_proj=True)
    t_rgh = _tex(nt, f"{pre}_Roughness.png", "Non-Color", mp.outputs["Vector"], (-660, 0), box_proj=True)
    t_nor = _tex(nt, f"{pre}_NormalGL.png", "Non-Color", mp.outputs["Vector"], (-660, -240), box_proj=True)

    tint = _mix_rgba(nt, "MULTIPLY", 0.72, (-220, 240))
    nt.links.new(t_col.outputs["Color"], tint.inputs[6])
    tint.inputs[7].default_value = (*hex_to_linear(tint_hex), 1.0)
    nt.links.new(tint.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.55
    mr.inputs["To Max"].default_value = 0.85
    mr.location = (-80, 0)
    nt.links.new(t_rgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.75
    nmap.location = (80, -220)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_grimy_skin_material(name="Mat_ChildSkin", base_hex="#D2A27E", soot_amt=0.20, use_mpfb_uv=True):
    """
    Real 1912 child worker skin, readable at poster distance:
    - Warm dermis with visible macro bloodflow mottling (redder cheeks/ears, paler chest)
    - Random Walk SSS [1.0, 0.38, 0.22] at a believable weight (not waxy plastic)
    - Real pore + crease micro-bump, so faces are not smooth mannequin surfaces
    - Workshop dust/soot packed on shins, knees and forearms/hands, face kept cleaner
    """
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1400, 0)

    # ---- macro bloodflow mottling (scale tuned to a 1.27 m body, not to a building) ----
    mottle = nt.nodes.new("ShaderNodeTexNoise")
    mottle.inputs["Scale"].default_value = 7.5
    mottle.inputs["Detail"].default_value = 5.0
    mottle.inputs["Roughness"].default_value = 0.55
    mottle.location = (-1120, 520)
    nt.links.new(tc.outputs["Object"], mottle.inputs["Vector"])

    r0, g0, b0 = hex_to_linear(base_hex)
    skin_var = _mix_rgba(nt, "MIX", 0.5, (-820, 520))
    nt.links.new(mottle.outputs["Fac"], skin_var.inputs["Factor"])
    skin_var.inputs[6].default_value = (r0 * 0.84, g0 * 0.82, b0 * 0.80, 1.0)
    skin_var.inputs[7].default_value = (min(1.0, r0 * 1.10), min(1.0, g0 * 1.02), min(1.0, b0 * 0.96), 1.0)

    base_out = skin_var.outputs[2]

    # ---- dust / soot mask: strong low on shins & boots, weaker on the face ----
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1120, 300)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    sn = nt.nodes.new("ShaderNodeTexNoise")
    sn.inputs["Scale"].default_value = 5.5
    sn.inputs["Detail"].default_value = 6.0
    sn.inputs["Roughness"].default_value = 0.62
    sn.location = (-1120, 120)
    nt.links.new(tc.outputs["Object"], sn.inputs["Vector"])

    dust_add = nt.nodes.new("ShaderNodeMath")
    dust_add.operation = "MULTIPLY_ADD"
    dust_add.inputs[1].default_value = 0.30
    dust_add.location = (-880, 200)
    nt.links.new(sn.outputs["Fac"], dust_add.inputs[0])
    nt.links.new(sep.outputs["Z"], dust_add.inputs[2])

    dust_z = nt.nodes.new("ShaderNodeMapRange")
    dust_z.inputs["From Min"].default_value = 0.52
    dust_z.inputs["From Max"].default_value = 0.92
    dust_z.inputs["To Min"].default_value = 1.0
    dust_z.inputs["To Max"].default_value = 0.0
    dust_z.location = (-660, 200)
    nt.links.new(dust_add.outputs["Value"], dust_z.inputs["Value"])

    # Hands and forearms sit at mid height but at the body's outer X.
    ax = nt.nodes.new("ShaderNodeMath")
    ax.operation = "ABSOLUTE"
    ax.location = (-1120, -40)
    nt.links.new(sep.outputs["X"], ax.inputs[0])

    arm_mask = nt.nodes.new("ShaderNodeMapRange")
    arm_mask.inputs["From Min"].default_value = 0.16
    arm_mask.inputs["From Max"].default_value = 0.26
    arm_mask.inputs["To Min"].default_value = 0.0
    arm_mask.inputs["To Max"].default_value = 0.55
    arm_mask.location = (-880, -40)
    nt.links.new(ax.outputs["Value"], arm_mask.inputs["Value"])

    dust_mask = nt.nodes.new("ShaderNodeMath")
    dust_mask.operation = "MAXIMUM"
    dust_mask.location = (-440, 200)
    nt.links.new(dust_z.outputs["Result"], dust_mask.inputs[0])
    nt.links.new(arm_mask.outputs["Result"], dust_mask.inputs[1])

    sr = nt.nodes.new("ShaderNodeValToRGB")
    sr.location = (-220, 200)
    sr.color_ramp.elements[0].position = 0.35
    sr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    sr.color_ramp.elements[1].position = 0.95
    sr.color_ramp.elements[1].color = (soot_amt, soot_amt, soot_amt, 1.0)
    nt.links.new(dust_mask.outputs["Value"], sr.inputs["Fac"])

    mix = _mix_rgba(nt, "MIX", 0.5, (60, 420))
    nt.links.new(sr.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(base_out, mix.inputs[6])
    mix.inputs[7].default_value = (0.145, 0.105, 0.078, 1.0)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    mr_rgh = nt.nodes.new("ShaderNodeMapRange")
    mr_rgh.inputs["To Min"].default_value = 0.40
    mr_rgh.inputs["To Max"].default_value = 0.66
    mr_rgh.location = (60, 260)
    nt.links.new(sr.outputs["Color"], mr_rgh.inputs["Value"])
    nt.links.new(mr_rgh.outputs["Result"], bsdf.inputs["Roughness"])

    _set_bsdf_input(bsdf, "Subsurface Weight", 0.24)
    _set_bsdf_input(bsdf, "Subsurface Radius", (1.0, 0.38, 0.22))
    _set_bsdf_input(bsdf, "Subsurface Scale", 0.012)
    _set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), 0.06)
    _set_bsdf_input(bsdf, "Sheen Roughness", 0.65)
    _set_bsdf_input(bsdf, "Specular IOR Level", 0.32)
    try:
        bsdf.subsurface_method = "RANDOM_WALK"
    except Exception:
        pass

    # ---- micro relief: pores + fine creases, visible at 600 px preview ----
    pore = nt.nodes.new("ShaderNodeTexVoronoi")
    pore.feature = "DISTANCE_TO_EDGE"
    pore.inputs["Scale"].default_value = 120.0
    pore.location = (-660, -260)
    nt.links.new(tc.outputs["Object"], pore.inputs["Vector"])

    crease = nt.nodes.new("ShaderNodeTexNoise")
    crease.inputs["Scale"].default_value = 32.0
    crease.inputs["Detail"].default_value = 6.0
    crease.location = (-660, -460)
    nt.links.new(tc.outputs["Object"], crease.inputs["Vector"])

    relief = _mix_rgba(nt, "MIX", 0.45, (-380, -320))
    nt.links.new(pore.outputs["Distance"], relief.inputs[6])
    nt.links.new(crease.outputs["Fac"], relief.inputs[7])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.004
    bump.location = (140, -300)
    nt.links.new(relief.outputs[2], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_realistic_eye_material(name="Mat_ChildEyes"):
    """Expressive dark warm-brown human eyes (avoids creepy blank-white unmapped sclera)."""
    mat, nt, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear("#1E140E"), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 1.0)
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.02)
    return mat


def make_hair_material(name="Mat_ChildHair", hex_col="#2D2016"):
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-600, 120)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 28.0
    n.inputs["Detail"].default_value = 6.0
    n.location = (-360, 120)
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    r0, g0, b0 = hex_to_linear(hex_col)
    mix = _mix_rgba(nt, "MIX", 0.5, (-80, 120))
    nt.links.new(n.outputs["Fac"], mix.inputs["Factor"])
    mix.inputs[6].default_value = (r0 * 0.65, g0 * 0.65, b0 * 0.65, 1.0)
    mix.inputs[7].default_value = (min(1.0, r0 * 1.35), min(1.0, g0 * 1.30), min(1.0, b0 * 1.25), 1.0)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.52
    _set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), 0.45)
    return mat


# ==============================================================================
# 5. VEHICLES OF ESCAPE (1909 MCGUFFEY PARCHMENT SSS=0.40 & GOLD-STAMPED LEATHER)
# ==============================================================================

def make_mcguffey_parchment_material(page_idx: int = 3):
    """
    Authentic 1909 Printed Parchment: Paper003 8K-PNG multiplied with high-res
    300-dpi 1909 McGuffey's Eclectic Primer page over sunlit ivory (#F6EAD2),
    with Random Walk SSS = 0.40, golden-amber radius [1.0, 0.58, 0.22]!
    """
    mat, nt, bsdf, out = _new_mat(f"Mat_McGuffeyParchment_p{page_idx:02d}")
    tc, mp = _add_mapping(nt, (1.0, 1.0, 1.0), coord_type="UV", loc=(-1100, 0))
    tc_p, mp_p = _add_mapping(nt, (2.5, 2.5, 2.5), coord_type="UV", loc=(-1100, -340))

    p_pre = "ambientcg/Paper003_8K-PNG/Paper003_8K-PNG"
    t_pcol = _tex(nt, f"{p_pre}_Color.png", "sRGB", mp_p.outputs["Vector"], (-740, 120))
    t_prgh = _tex(nt, f"{p_pre}_Roughness.png", "Non-Color", mp_p.outputs["Vector"], (-740, -140))
    t_pnor = _tex(nt, f"{p_pre}_NormalGL.png", "Non-Color", mp_p.outputs["Vector"], (-740, -400))

    page_rel = f"documents/mcguffey/page-{page_idx:02d}.png"
    t_page = _tex(nt, page_rel, "sRGB", mp.outputs["Vector"], (-740, 420))
    t_page.extension = "CLIP"

    # Warm sunlit ivory tint on Paper003
    ivory = _mix_rgba(nt, "MULTIPLY", 0.90, (-340, 180))
    nt.links.new(t_pcol.outputs["Color"], ivory.inputs[6])
    ivory.inputs[7].default_value = (*hex_to_linear("#F6EAD2"), 1.0)

    # Multiply 1909 printed ink scan onto fibrous parchment
    ink = _mix_rgba(nt, "MULTIPLY", 0.86, (0, 280))
    nt.links.new(ivory.outputs[2], ink.inputs[6])
    nt.links.new(t_page.outputs["Color"], ink.inputs[7])
    nt.links.new(ink.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.62
    mr.inputs["To Max"].default_value = 0.86
    mr.location = (80, -80)
    nt.links.new(t_prgh.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Golden-amber translucent parchment glow (SSS = 0.40)
    _set_bsdf_input(bsdf, "Subsurface Weight", 0.40)
    _set_bsdf_input(bsdf, "Subsurface Radius", (1.0, 0.58, 0.22))
    _set_bsdf_input(bsdf, "Subsurface Scale", 0.045)
    try:
        bsdf.subsurface_method = "RANDOM_WALK"
    except Exception:
        pass
    # Subtle sunlit warmth boost so sky pages pop crisply against clouds
    _set_bsdf_input(bsdf, "Emission Color", (*hex_to_linear("#FFE3B0"), 1.0))
    _set_bsdf_input(bsdf, "Emission Strength", 0.06)

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.45
    nmap.location = (180, -340)
    nt.links.new(t_pnor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_antique_book_leather_material():
    """Harvests 8K gold-stamped leather maps from book_encyclopedia_set_01 + Leather030."""
    mat, nt, bsdf, _ = _new_mat("Mat_AntiqueBookLeather")
    tc, mp = _add_mapping(nt, (1.0, 1.0, 1.0), coord_type="UV", loc=(-1000, 0))
    pre = "polyhaven/book_encyclopedia_set_01/textures/book_encyclopedia_set_01_cover"
    t_col = _tex(nt, f"{pre}_diff_8k.jpg", "sRGB", mp.outputs["Vector"], (-660, 280))
    t_arm = _tex(nt, f"{pre}_arm_8k.jpg", "Non-Color", mp.outputs["Vector"], (-660, 20))
    t_nor = _tex(nt, f"{pre}_nor_gl_8k.jpg", "Non-Color", mp.outputs["Vector"], (-660, -240))

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-320, 20)
    nt.links.new(t_arm.outputs["Color"], sep.inputs["Color"])

    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85
    nmap.location = (60, -220)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ==============================================================================
# 6. OPENVDB VOLUMETRIC SHADERS (3 ATMOSPHERIC ZONES + GOD-RAY AIR)
# ==============================================================================

def make_vdb_volume_material(
    name: str,
    color_rgb: tuple,
    density_mult: float = 1.0,
    anisotropy: float = 0.5,
    absorption_hex: str = None,
    emission_rgb: tuple = (0.0, 0.0, 0.0),
    emission_strength: float = 0.0,
):
    """OpenVDB Volume shader reading the 'density' grid cleanly in Cycles."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.location = (300, 0)
    pv.inputs["Color"].default_value = (*color_rgb, 1.0)
    pv.inputs["Anisotropy"].default_value = anisotropy
    pv.inputs["Density Attribute"].default_value = "density"
    if absorption_hex and "Absorption Color" in pv.inputs:
        pv.inputs["Absorption Color"].default_value = (*hex_to_linear(absorption_hex), 1.0)
    pv.inputs["Emission Color"].default_value = (*emission_rgb, 1.0)
    pv.inputs["Emission Strength"].default_value = emission_strength

    # Scale VDB density grid explicitly via Attribute node
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "density"
    attr.location = (-280, 80)

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = density_mult
    mul.location = (20, 80)
    nt.links.new(attr.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], pv.inputs["Density"])
    # Clear density attribute override when driving Density socket directly
    pv.inputs["Density Attribute"].default_value = ""

    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_vdb_explosion_material(
    name: str = "Mat_VDB_FactoryExplosion",
    density_mult: float = 1.45,
    flame_strength: float = 4.6,
):
    """OpenVDB Explosion shader reading BOTH 'density' (dark soot plume) and 'flames' (rich fiery orange-crimson core, unclipped!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.location = (420, 0)
    pv.inputs["Color"].default_value = (0.09, 0.08, 0.08, 1.0)
    pv.inputs["Anisotropy"].default_value = 0.40
    if "Absorption Color" in pv.inputs:
        pv.inputs["Absorption Color"].default_value = (*hex_to_linear("#100A08"), 1.0)
    pv.inputs["Density Attribute"].default_value = ""

    attr_d = nt.nodes.new("ShaderNodeAttribute")
    attr_d.attribute_name = "density"
    attr_d.location = (-280, 160)
    mul_d = nt.nodes.new("ShaderNodeMath")
    mul_d.operation = "MULTIPLY"
    mul_d.inputs[1].default_value = density_mult
    mul_d.location = (40, 160)
    nt.links.new(attr_d.outputs["Fac"], mul_d.inputs[0])
    nt.links.new(mul_d.outputs["Value"], pv.inputs["Density"])

    attr_f = nt.nodes.new("ShaderNodeAttribute")
    attr_f.attribute_name = "flames"
    attr_f.location = (-360, -140)

    mr_f = nt.nodes.new("ShaderNodeMapRange")
    mr_f.clamp = True
    mr_f.inputs["From Min"].default_value = 0.08
    mr_f.inputs["From Max"].default_value = 0.92
    mr_f.inputs["To Min"].default_value = 0.0
    mr_f.inputs["To Max"].default_value = 1.0
    mr_f.location = (-160, -140)
    nt.links.new(attr_f.outputs["Fac"], mr_f.inputs["Value"])

    ramp_f = nt.nodes.new("ShaderNodeValToRGB")
    ramp_f.location = (40, -100)
    ramp_f.color_ramp.elements[0].position = 0.0
    ramp_f.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = ramp_f.color_ramp.elements.new(0.22)
    e1.color = (*hex_to_linear("#5E0700"), 1.0)
    e2 = ramp_f.color_ramp.elements.new(0.58)
    e2.color = (*hex_to_linear("#D62800"), 1.0)
    ramp_f.color_ramp.elements[1].position = 1.0
    ramp_f.color_ramp.elements[1].color = (*hex_to_linear("#FF7B1F"), 1.0)
    nt.links.new(mr_f.outputs["Result"], ramp_f.inputs["Fac"])
    nt.links.new(ramp_f.outputs["Color"], pv.inputs["Emission Color"])

    mul_f = nt.nodes.new("ShaderNodeMath")
    mul_f.operation = "MULTIPLY"
    mul_f.inputs[1].default_value = flame_strength
    mul_f.location = (120, -280)
    nt.links.new(mr_f.outputs["Result"], mul_f.inputs[0])
    nt.links.new(mul_f.outputs["Value"], pv.inputs["Emission Strength"])

    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_godray_air_material():
    """Subtle volumetric scattering air box strictly for upper-right golden god-ray shafts."""
    mat = bpy.data.materials.new("Mat_GodRayAir")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.location = (300, 0)
    pv.inputs["Color"].default_value = (1.0, 0.88, 0.68, 1.0)
    pv.inputs["Anisotropy"].default_value = 0.72

    # Fade density toward edges so no air-box seams ever appear
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-560, 0)
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    vlen.location = (-340, 0)
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.15
    mr.inputs["From Max"].default_value = 0.50
    mr.inputs["To Min"].default_value = 0.0085
    mr.inputs["To Max"].default_value = 0.0
    mr.location = (-100, 0)
    nt.links.new(vlen.outputs["Value"], mr.inputs["Value"])

    nt.links.new(mr.outputs["Result"], pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_sun_mote_material():
    mat = bpy.data.materials.new("Mat_GoldenDustMote")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*hex_to_linear("#FFD78A"), 1.0)
    em.inputs["Strength"].default_value = 9.5
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ==============================================================================
# 7. 3D GILDED-IRON TITLE SHADERS ("END CHILD" & "LABOR.")
# ==============================================================================

def make_gilded_iron_title_material(name: str, face_hex: str, face_rough: float = 0.46):
    """
    Weathered gilded iron (Metallic = 0.90) using Geometry->Pointiness + fine Noise:
    - Flat faces: oxidized iron (#242220) or burnished crimson-iron (#9E2618) + Metal034 micro-bump
    - Chiseled bevels: antique brass-gold (#CCA254, Roughness = 0.22)
    """
    mat, nt, bsdf, _ = _new_mat(name)
    tc, mp = _add_mapping(nt, (6.0, 6.0, 6.0), coord_type="Object", loc=(-1100, -240))
    t_nor = _tex(
        nt,
        "ambientcg/Metal034_8K-PNG/Metal034_8K-PNG_NormalGL.png",
        "Non-Color",
        mp.outputs["Vector"],
        (-740, -280),
        box_proj=True,
    )

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-840, 340)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    noise.location = (-840, 120)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Combine Pointiness + slight Noise to isolate chiseled bevel edges
    add_n = nt.nodes.new("ShaderNodeMath")
    add_n.operation = "MULTIPLY_ADD"
    add_n.inputs[1].default_value = 0.045
    add_n.location = (-560, 260)
    nt.links.new(noise.outputs["Fac"], add_n.inputs[0])
    nt.links.new(geom.outputs["Pointiness"], add_n.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-320, 280)
    ramp.color_ramp.elements[0].position = 0.515
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.575
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(add_n.outputs["Value"], ramp.inputs["Fac"])

    mix_col = _mix_rgba(nt, "MIX", 0.5, (20, 260))
    nt.links.new(ramp.outputs["Color"], mix_col.inputs["Factor"])
    mix_col.inputs[6].default_value = (*hex_to_linear(face_hex), 1.0)
    mix_col.inputs[7].default_value = (*hex_to_linear("#CCA254"), 1.0)
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mix_rgh = nt.nodes.new("ShaderNodeMix")
    mix_rgh.data_type = "FLOAT"
    mix_rgh.inputs[2].default_value = face_rough
    mix_rgh.inputs[3].default_value = 0.22
    mix_rgh.location = (60, 40)
    nt.links.new(ramp.outputs["Color"], mix_rgh.inputs["Factor"])
    nt.links.new(mix_rgh.outputs[0], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.90

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.32
    nmap.location = (120, -240)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_blood_material(name="Mat_BloodStain", hex_col="#780404"):
    """Fresh wet arterial-to-oxidized blood: readable under chiaroscuro with wet specular sheen & SSS."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    r, g, b = hex_to_linear(hex_col)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Metallic"].default_value = 0.0
    _set_bsdf_input(bsdf, "Subsurface Weight", 0.22)
    _set_bsdf_input(bsdf, "Subsurface Radius", (1.0, 0.06, 0.04))
    _set_bsdf_input(bsdf, "Subsurface Scale", 0.015)
    _set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.88)
    _set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    return mat


def create_all_materials() -> dict:
    """Instantiate the full verified shader dictionary once."""
    mats = {
        "soot_cliff_main": make_soot_cliff_material("Mat_SootCliffMain", "Rock035", scale=2.2, disp_scale=0.14),
        "soot_cliff_scree": make_soot_cliff_material("Mat_SootCliffScree", "Gravel022", scale=4.0, disp_scale=0.06),
        "abyss_floor": make_abyss_floor_material(),
        "factory_brick": make_factory_ruin_brick_material(),
        "rusted_steel": make_master_rusted_steel_material("Mat_RustedSteel", spike_tip_stain=False),
        "spike_steel": make_master_rusted_steel_material("Mat_SpikeSteelStained", spike_tip_stain=True),
        "capitalist_wool": make_capitalist_overcoat_material(),
        "capitalist_steel": make_capitalist_steel_material(),
        "capitalist_coal": make_capitalist_coal_material(),
        "capitalist_money": make_capitalist_dollar_material(),
        "capitalist_gold_coin": make_capitalist_gold_coin_material(),
        "capitalist_dirt": make_capitalist_dirt_material(),
        "tophat_black": make_capitalist_steel_material(),
        "tophat_crimson_band": make_capitalist_dollar_material(),
        "tarnished_brass": make_tarnished_brass_material(),
        "face_void": make_void_face_shell_material(),
        "crimson_eyes": make_agx_crimson_eyes_material(),
        "brim_haze": make_brim_crimson_haze_material(),
        "cigar_ember": make_cigar_ember_material(),
        "child_wool_charcoal": make_child_wool_material("Mat_ChildWool_Charcoal", "#242528", 0.92),
        "child_wool_brown": make_child_wool_material("Mat_ChildWool_Brown", "#4A3222", 0.90),
        "child_wool_slate": make_child_wool_material("Mat_ChildWool_Slate", "#28323E", 0.91),
        "child_wool_olive": make_child_wool_material("Mat_ChildWool_Olive", "#373A28", 0.93),
        "child_wool_ochre": make_child_wool_material("Mat_ChildWool_Ochre", "#64482A", 0.89),
        "child_shirt_grime": make_child_wool_material("Mat_ChildShirt_Grime", "#6E5C45", 0.92),
        "child_boots": make_worn_leather_material("Mat_ChildBoots", "#2E2017", "Leather026"),
        "child_belt": make_worn_leather_material("Mat_ChildBelt", "#22160F", "Leather030"),
        "child_eyes": make_realistic_eye_material("Mat_ChildEyes"),
        "blood_stain": make_blood_material("Mat_BloodStain", "#580303"),
        "ivory_teeth": make_tophat_silk_material("Mat_BaronTeeth", "#A89B82", roughness=0.35),
        "child_skin_a": make_grimy_skin_material("Mat_ChildSkinA", "#C99A78", 0.20, use_mpfb_uv=True),
        "child_skin_b": make_grimy_skin_material("Mat_ChildSkinB", "#B5825F", 0.24, use_mpfb_uv=True),
        "child_skin_c": make_grimy_skin_material("Mat_ChildSkinC", "#8F6247", 0.26, use_mpfb_uv=True),
        "child_skin_d": make_grimy_skin_material("Mat_ChildSkinD", "#D6A98A", 0.18, use_mpfb_uv=True),
        "capitalist_skin": make_capitalist_iron_skin_material(),
        "hair_dark": make_hair_material("Mat_HairDark", "#1F1610"),
        "hair_brown": make_hair_material("Mat_HairBrown", "#3B2819"),
        "hair_dirty_blond": make_hair_material("Mat_HairDirtyBlond", "#6B5538"),
        "book_leather": make_antique_book_leather_material(),
        "vdb_abyss_dust": make_vdb_volume_material(
            "Mat_VDB_AbyssDust",
            color_rgb=(0.20, 0.19, 0.18),
            density_mult=0.42,
            anisotropy=0.45,
            absorption_hex="#262422",
        ),
        "vdb_coal_smoke": make_vdb_volume_material(
            "Mat_VDB_CoalSmoke",
            color_rgb=(0.13, 0.14, 0.16),
            density_mult=0.55,
            anisotropy=0.55,
            absorption_hex="#222428",
        ),
        "vdb_title_wisp": make_vdb_volume_material(
            "Mat_VDB_TitleWisp",
            color_rgb=(0.16, 0.18, 0.22),
            density_mult=0.14,
            anisotropy=0.58,
            absorption_hex="#222428",
        ),
        "vdb_divine_cloud": make_vdb_volume_material(
            "Mat_VDB_DivineCloud",
            color_rgb=(0.45, 0.42, 0.38),
            density_mult=0.26,
            anisotropy=0.66,
        ),
        "vdb_explosion": make_vdb_explosion_material(
            "Mat_VDB_FactoryExplosion",
            density_mult=1.45,
            flame_strength=4.6,
        ),
        "godray_air": make_godray_air_material(),
        "sun_mote": make_sun_mote_material(),
        "title_iron": make_gilded_iron_title_material("Mat_TitleIron", "#242220", 0.48),
        "title_crimson": make_gilded_iron_title_material("Mat_TitleCrimson", "#9E2618", 0.40),
    }
    # Preload 8 varied 1909 McGuffey printed parchment shaders (pages 3..22 have rich text & woodcuts)
    for idx in (3, 5, 7, 9, 11, 14, 17, 21):
        mats[f"parchment_{idx}"] = make_mcguffey_parchment_material(idx)
    return mats
