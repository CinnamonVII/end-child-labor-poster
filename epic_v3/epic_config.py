"""
epic_config.py — Single source of truth for paths, strict disk hygiene,
Blender version compatibility, collections, and 5-zone framing constants.
"""
import math
import os
from pathlib import Path
import bpy
from mathutils import Vector

# Single top-level constant — override via env var POSTER_ASSET_ROOT on Colab/cloud
ASSET_ROOT = os.environ.get(
    "POSTER_ASSET_ROOT",
    "/home/deck/child_labor_reform_poster/poster_assets_2",
)
WORK_ROOT = os.environ.get(
    "POSTER_WORK_ROOT",
    "/home/deck/child_labor_reform_poster",
)
BASE_CHILD_BLEND = (
    Path(__file__).resolve().parent / "base_child_local.blend"
    if (Path(__file__).resolve().parent / "base_child_local.blend").exists()
    else Path(WORK_ROOT) / "base_child_local.blend"
)

# Forbidden substrings / filenames (Strict Disk Hygiene)
BANNED_PATTERNS = (
    "_NormalDX.png",
    "_nor_dx_8k.exr",
    "_nor_dx_",
    "Montserrat-SemiBold.ttf",
)
BANNED_VDB_FRAMES = {f"ground_explosion_{i:04d}.vdb" for i in range(188, 200)}


def asset_path(rel: str) -> str:
    """Resolve an asset relative to ASSET_ROOT with strict disk hygiene enforcement."""
    p = Path(ASSET_ROOT) / rel
    s = str(p)
    for bad in BANNED_PATTERNS:
        if bad in s:
            raise ValueError(f"DISK HYGIENE VIOLATION: banned asset pattern '{bad}' in {s}")
    if p.name in BANNED_VDB_FRAMES:
        raise ValueError(f"DISK HYGIENE VIOLATION: empty tail VDB frame banned: {s}")
    if "ambientcg" in s.lower() and s.lower().endswith(".blend"):
        raise ValueError(f"DISK HYGIENE VIOLATION: ambientCG preview blend banned: {s}")
    if not p.exists():
        raise FileNotFoundError(f"Verified asset missing on disk: {s}")
    return s


def blender_version() -> tuple:
    return bpy.app.version


def is_blender_5() -> bool:
    return bpy.app.version >= (5, 0, 0)


def is_blender_44_plus() -> bool:
    return bpy.app.version >= (4, 4, 0)


def hex_to_linear(hex_str: str) -> tuple:
    """Convert sRGB #RRGGBB hex string to linear RGB tuple (r, g, b)."""
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (s2l(r), s2l(g), s2l(b))


def clear_scene():
    """Reset the entire Blender scene cleanly."""
    scene = bpy.context.scene
    for vl in list(scene.view_layers)[1:]:
        scene.view_layers.remove(vl)
    if hasattr(scene, "compositing_node_group") and scene.compositing_node_group:
        old_cg = scene.compositing_node_group
        scene.compositing_node_group = None
        if old_cg.users == 0:
            bpy.data.node_groups.remove(old_cg)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for coll in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.materials,
        bpy.data.worlds,
        bpy.data.node_groups,
        bpy.data.fonts,
        bpy.data.volumes,
        bpy.data.images,
        bpy.data.armatures,
    ):
        for item in list(coll):
            try:
                if item.users == 0:
                    coll.remove(item)
            except Exception:
                pass


def ensure_collection(name: str, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_obj(obj, col):
    """Link object exclusively into target collection."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def set_smooth(obj, smooth=True):
    if obj.type != "MESH" or not obj.data.polygons:
        return
    obj.data.polygons.foreach_set("use_smooth", [smooth] * len(obj.data.polygons))
    obj.data.update()


def recenter_mesh_to_origin(obj, z_bottom=False):
    """Shift mesh vertices so bounding-box center (or bottom-center) sits at local (0,0,0)."""
    bpy.context.view_layer.update()
    verts = obj.data.vertices
    if not verts:
        return
    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    zs = [v.co.z for v in verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = min(zs) if z_bottom else 0.5 * (min(zs) + max(zs))
    offset = Vector((cx, cy, cz))
    for v in verts:
        v.co -= offset
    obj.data.update()


# ==============================================================================
# MASTER 5-ZONE SPATIAL ANCHORS (2:3 Vertical Camera @ 36mm, Y=-14.5, Z=4.2, +4deg)
# ==============================================================================
CAM_LOC = Vector((0.0, -14.5, 4.2))
CAM_PITCH_DEG = 4.0  # 90 + 4 = 94 deg X rotation -> slight heroic upward tilt
CAM_LENS_MM = 36.0

# Key hero spatial coordinates so all modules align tightly without clipping
CLIFF_LIP = Vector((-0.72, 0.0, 5.05))          # Edge of the overhanging precipice
CAPITALIST_BASE = Vector((-3.45, 0.85, 4.92))   # Giant feet lunging forward along left cliff plateau
CAPITALIST_HAND_TARGET = Vector((-0.72, -1.35, 5.96))  # Giant claw lunging past cliff lip toward Jumper's heels
HERO_JUMPER_POS = Vector((0.35, -1.35, 5.95))   # Mid-leap child over open chasm, reaching right
HERO_PLANE_POS = Vector((2.92, -1.25, 5.24))    # Hero rescue paper airplane banking steeply upward-right
HERO_RESCUER_POS = Vector((2.74, -1.28, 5.18))  # Rescuing child kneeling flush on plane reaching left!
DOF_FOCUS_POINT = Vector((1.35, -1.35, 6.15))   # Midpoint between reaching hands!
FG_SPIKE_BASE = Vector((-0.78, -7.85, 2.02))    # Lower-left base rising diagonally into open chasm
FG_SPIKE_TIP = Vector((0.36, -7.35, 3.48))      # Thick bloodied spearhead punching 55cm OUT of child's back in front of glowing fire!
ABYSS_FLOOR_Z = -1.85                           # Deep chasm floor elevation
SUN_BREAK_DIR = Vector((5.5, 16.0, 12.6))       # Upper-right divine golden sky break
