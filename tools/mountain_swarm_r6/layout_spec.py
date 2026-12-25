"""
Shared Spatial & Material Contract for the 14-Module Carved-Mountain Swarm (Round 5).
Every independent building module imports coordinates, heights, colors, and helper
utilities from this single source of truth so all 14 .glb collections snap cleanly
with ZERO clipping, ZERO floating geometry, and ZERO Z-fighting.

Coordinate convention (Blender Z-up):
  -X = Left, +X = Right, -Y = Front (hero camera side), +Y = Rear, +Z = Up
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SWARM_ROOT = "/working_dir/c_a2c257f1d10883ea/artifacts/file_generation/ttl=63d/intermediate/mountain_swarm_r5"
GLB_DIR = f"{SWARM_ROOT}/glb"
RENDER_DIR = f"{SWARM_ROOT}/renders"
MODULES_DIR = f"{SWARM_ROOT}/modules"

# ---------------------------------------------------------------------------
# LOCKED LANDMARK ANCHORS (match Phase 4 v5 silhouette & proportions 1:1)
# ---------------------------------------------------------------------------
ANCHORS = {
    "cloning_bay":       {"center": (0.0, -14.2, 0.0),   "floor_z": 0.0,  "radius": 6.4},
    "amethyst_vault":    {"center": (-20.0, -8.0, 2.0),  "floor_z": 2.0,  "radius": 5.5},
    "bio_foundry":       {"center": (19.0, -8.0, 1.6),   "floor_z": 1.6,  "radius": 5.5},
    "right_landing_pad": {"center": (25.5, -16.2, 1.6),  "floor_z": 1.6,  "radius": 4.0},
    "wind_armory":       {"center": (-19.2, 3.8, 13.8),  "floor_z": 13.8, "radius": 5.8},
    "central_crater":    {"center": (0.0, 3.5, 11.5),    "floor_z": 4.5,  "rim_z": 11.8, "radius": 8.2},
    "obsidian_fortress": {"center": (13.2, 8.2, 15.8),   "floor_z": 15.8, "radius": 5.2},
    "volcanic_spire":    {"center": (18.8, 0.5, 10.6),   "floor_z": 10.6, "radius": 3.8},
    "summit_astrolabe":  {"center": (0.0, 11.5, 21.8),   "floor_z": 21.8, "radius": 4.6},
    "sky_maze_tower":    {"center": (36.5, 17.5, 20.5),  "floor_z": 21.5, "radius": 5.2},
    "sky_portal":        {"center": (29.8, 12.2, 24.5),  "radius": 2.3},
}

# Exact 4 cannons -> 4 dotted launch arcs converging into sky_portal
CANNON_POSITIONS = [
    (10.6, 8.2, 20.2),   # Fortress roof left
    (15.8, 8.2, 20.2),   # Fortress roof right
    (22.6, -1.2, 11.2),  # Lower-right volcanic ridge upper
    (26.2, -4.8, 10.6),  # Lower-right volcanic ridge lower
]

# Crater stacked rings & grapple pylons (2L, 2R)
CRATER_RINGS_Z = [12.4, 15.2, 18.0]
CRATER_PYLONS = [
    (-7.8, 1.8, 14.8),   # Left front
    (-7.8, 5.4, 14.8),   # Left back
    (7.8, 1.8, 14.8),    # Right front
    (7.8, 5.4, 14.8),    # Right back
]

# 5 Tier Gates along unidirectional rising spiral (exact exit-side progression)
# Facing angles (yaw in radians) align arch opening tangent to pathway.
TIER_GATES = [
    {"id": "T1", "name": "Green",  "pos": (-11.8, -14.2, 1.8), "yaw": math.radians(15),   "color": (0.08, 0.92, 0.34, 1.0)},
    {"id": "T2", "name": "Cyan",   "pos": (-10.2, -6.2, 5.6),  "yaw": math.radians(-18),  "color": (0.04, 0.85, 0.96, 1.0)},
    {"id": "T3", "name": "Blue",   "pos": (9.2, -4.5, 9.0),    "yaw": math.radians(160),  "color": (0.10, 0.42, 0.98, 1.0)},
    {"id": "T4", "name": "Orange", "pos": (-10.8, 1.8, 13.4),  "yaw": math.radians(-22),  "color": (0.98, 0.40, 0.05, 1.0)},
    {"id": "T5", "name": "Gold",   "pos": (-7.8, 9.2, 18.8),   "yaw": math.radians(-38),  "color": (1.00, 0.80, 0.08, 1.0)},
]

# Continuous centerline waypoints for Spiral Viaduct & R6 Clone Marching
# (x, y, z, segment_color_name) — color applies STRICTLY on EXIT side of each gate!
SPIRAL_PATH = [
    (-5.0, -15.5, 0.05, "gray"),
    (-8.4, -15.2, 0.75, "gray"),
    (-11.8, -14.2, 1.80, "green"),   # T1 Green gate
    (-13.8, -11.4, 3.10, "green"),
    (-13.2, -8.2, 4.45, "green"),
    (-10.2, -6.2, 5.60, "cyan"),     # T2 Cyan gate
    (-4.5, -5.8, 6.65, "cyan"),
    (1.8, -5.6, 7.65, "cyan"),
    (7.2, -5.0, 8.55, "cyan"),
    (9.2, -4.5, 9.00, "blue"),       # T3 Blue gate
    (4.0, -1.6, 10.35, "blue"),
    (-2.8, -0.8, 11.75, "blue"),
    (-8.6, 0.1, 12.75, "blue"),
    (-10.8, 1.8, 13.40, "orange"),   # T4 Orange gate
    (-12.4, 5.0, 15.20, "orange"),
    (-10.8, 7.8, 17.10, "orange"),
    (-7.8, 9.2, 18.80, "gold"),      # T5 Gold gate
    (-4.5, 11.0, 20.50, "gold"),
    (-1.8, 11.5, 21.80, "gold"),
]

# Right bridge from Cloning Bay apron across right waterfall to Bio-Foundry
RIGHT_BRIDGE_PATH = [
    (6.8, -15.0, 0.15),
    (10.0, -14.5, 0.95),
    (13.2, -13.6, 1.45),
    (16.2, -12.0, 1.60),
    (18.5, -10.5, 1.60),
]

# Twin waterfalls (top_xyz -> bottom_xyz)
WATERFALLS = [
    {"name": "WF_Left_Upper",  "top": (-14.8, -5.8, 11.2), "bot": (-16.2, -11.5, 2.2), "width": 2.4},
    {"name": "WF_Left_Lower",  "top": (-16.8, -13.0, 2.0), "bot": (-17.8, -16.8, -10.5), "width": 3.0},
    {"name": "WF_Right_Upper", "top": (12.2, -5.8, 10.2),  "bot": (11.5, -12.5, 0.6),  "width": 2.8},
    {"name": "WF_Right_Lower", "top": (11.2, -14.8, 0.4),  "bot": (11.6, -18.2, -11.0), "width": 3.2},
]

# 4 Flanking Satellite Floating Rock Islets
SATELLITE_ISLETS = [
    {"pos": (-31.0, -5.0, 5.5),   "scale": (4.2, 3.6, 5.2)},
    {"pos": (-28.5, 8.0, 11.5),   "scale": (3.2, 2.8, 4.0)},
    {"pos": (31.5, -9.5, 2.5),    "scale": (3.8, 3.4, 4.6)},
    {"pos": (36.0, 1.5, 8.5),     "scale": (3.4, 3.0, 4.2)},
]

# ---------------------------------------------------------------------------
# 28 VERIFIED ROBLOX FLOOR UPGRADE BUTTONS (flush on walkable flat decks!)
# (zone, x, y, floor_z, rgb_tuple, radius)
# ---------------------------------------------------------------------------
BUTTON_COLORS = {
    "cyan":    (0.05, 0.85, 1.00),
    "magenta": (0.92, 0.16, 0.88),
    "gold":    (1.00, 0.80, 0.10),
    "lime":    (0.18, 0.96, 0.25),
    "green":   (0.06, 0.86, 0.30),
    "blue":    (0.10, 0.44, 1.00),
    "orange":  (1.00, 0.42, 0.05),
    "red":     (0.98, 0.18, 0.16),
    "purple":  (0.68, 0.22, 0.98),
}

FLOOR_BUTTONS = [
    # Cloning Bay apron (4 distinct hues, wide clearance from central conduit & curbs!)
    ("Bay_Vat2",       -4.8, -19.2, 0.0, "cyan",    0.92),
    ("Bay_Vat3",       -2.2, -19.8, 0.0, "magenta", 0.92),
    ("Bay_MegaBay",     2.2, -19.8, 0.0, "gold",    0.92),
    ("Bay_SpawnRate",   4.8, -19.2, 0.0, "lime",    0.92),
    # Amethyst Vault (3)
    ("Vault_Unlock",  -16.8, -10.8, 2.0, "purple",  0.85),
    ("Vault_Collect", -19.8, -11.4, 2.0, "gold",    0.85),
    ("Vault_Drill",   -22.8, -10.8, 2.0, "green",   0.85),
    # Bio-Foundry & Right Pad (4)
    ("Bio_Bridge",     15.2, -11.4, 1.6, "green",   0.85),
    ("Bio_Vat",        18.2, -11.8, 1.6, "lime",    0.85),
    ("Bio_Smelter",    21.2, -11.8, 1.6, "gold",    0.85),
    ("Bio_PadUnlock",  22.8, -14.8, 1.6, "cyan",    0.85),
    # Adjacent Gate Upgrade Pads T1-T5 (5)
    ("Gate_T1_Pad",    -9.2, -16.8, 0.3, "green",   0.78),
    ("Gate_T2_Pad",   -12.6, -5.8,  5.6, "cyan",    0.78),
    ("Gate_T3_Pad",    11.4, -3.6,  9.0, "blue",    0.78),
    ("Gate_T4_Pad",   -13.2,  2.2, 13.4, "orange",  0.78),
    ("Gate_T5_Pad",    -9.8, 10.6, 18.8, "gold",    0.78),
    # Wind Armory plateau (2)
    ("Wind_Mill1",    -17.2, -0.4, 13.8, "green",   0.88),
    ("Wind_Mill2",    -21.5, -0.2, 13.8, "gold",    0.88),
    # Central Crater Rim (3)
    ("Crater_Ring1",   -5.6, -1.2, 11.8, "cyan",    0.82),
    ("Crater_Ring2",    0.0, -2.0, 11.8, "gold",    0.82),
    ("Crater_Pylons",   5.6, -1.2, 11.8, "cyan",    0.82),
    # Artillery / Volcanic Ridge (4)
    ("Art_Cannon1",     9.8,  5.0, 15.8, "red",     0.82),
    ("Art_Cannon2",    16.2,  5.0, 15.8, "orange",  0.82),
    ("Art_Cannon3",    21.8, -3.0, 10.6, "gold",    0.82),
    ("Art_Cannon4",    24.6, -6.2, 10.6, "green",   0.82),
    # Summit Astrolabe dais (3)
    ("Astro_Beam",     -3.0,  9.6, 21.8, "gold",    0.80),
    ("Astro_Ascend",    3.0,  9.6, 21.8, "gold",    0.80),
    ("Astro_Relic",     0.0, 15.2, 21.8, "cyan",    0.80),
]

# ---------------------------------------------------------------------------
# SHARED MATERIAL & SCENE HELPERS (Blender 3.4.1 compatible!)
# ---------------------------------------------------------------------------
def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col

def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def make_mat(name, base_color, roughness=0.55, metallic=0.0, emission_color=None, emission_strength=0.0, alpha=1.0, transmission=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bc = (*base_color[:3], 1.0)
    bsdf.inputs["Base Color"].default_value = bc
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if transmission > 0.0 and "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    if emission_color is not None and emission_strength > 0.0:
        ec = (*emission_color[:3], 1.0)
        bsdf.inputs["Emission"].default_value = ec
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat

def set_flat(obj):
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [False] * len(obj.data.polygons))
        obj.data.update()

def set_smooth(obj):
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()

def export_collection_glb(col_name, out_path):
    """Exports a single collection cleanly as an uncompressed .glb for Roblox Studio."""
    bpy.ops.object.select_all(action="DESELECT")
    col = bpy.data.collections.get(col_name)
    if not col:
        return 0
    count = 0
    for obj in col.objects:
        if obj.type in ("MESH", "CURVE"):
            obj.select_set(True)
            count += 1
    if count == 0:
        return 0
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    bpy.ops.object.select_all(action="DESELECT")
    return count
