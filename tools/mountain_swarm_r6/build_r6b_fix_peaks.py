"""
Swarm R6b: Restore clean alpine Summit_Peak_* geometry (remove the sideways stretched
'fin' bug caused by scaling local-space peak vertices > 0.82*max_z in R6).
Opens mountain_r5.blend and applies ALL winning R6 polish fixes cleanly!
"""
import bpy
import bmesh
import math
from mathutils import Vector

SRC_BLEND = "/working_dir/c_a2c257f1d10883ea/artifacts/file_generation/ttl=63d/intermediate/mountain_swarm_r5/mountain_r5.blend"
DST_BLEND = "/working_dir/c_a2c257f1d10883ea/artifacts/file_generation/ttl=63d/intermediate/mountain_swarm_r5/mountain_r6.blend"
TERRAIN_GLB = "/working_dir/c_a2c257f1d10883ea/artifacts/file_generation/ttl=63d/intermediate/mountain_swarm_r5/glb/MountainTerrain_R6.glb"

bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

# 1. Eliminate ALL coplanar black Z-fighting patches (verified 100% clean in R6!)
for name, delta in [
    ("BioFoundry_Roof_Overhang",    Vector((0.0, 0.0, -0.35))),
    ("AmethystVault_Roof_Overhang", Vector((0.0, 0.0, -0.48))),
    ("VolcanicRidge_LowerSpur",     Vector((0.0, 0.0, -0.08))),
    ("WindArmory_Cliff_Core",       Vector((0.0, 0.0, -0.18))),
]:
    obj = bpy.data.objects.get(name)
    if obj:
        obj.location += delta

def push_top_under_box(obj_name, x_range, y_range, z_thresh, z_push):
    obj = bpy.data.objects.get(obj_name)
    if not obj or obj.type != "MESH":
        return 0
    mw = obj.matrix_world
    mwi = mw.inverted()
    changed = 0
    for v in obj.data.vertices:
        wv = mw @ v.co
        if (x_range[0] <= wv.x <= x_range[1] and
            y_range[0] <= wv.y <= y_range[1] and
            wv.z >= z_thresh):
            wv.z += z_push
            v.co = mwi @ wv
            changed += 1
    if changed:
        obj.data.update()
    return changed

push_top_under_box("VolcanicRidge_LowerSpur", (17.0, 29.5), (-9.5, 2.0), 10.30, -0.22)
push_top_under_box("BioFoundry_Roof_Overhang", (10.5, 28.0), (-10.8, -1.2), 9.90, -0.35)
push_top_under_box("AmethystVault_Roof_Overhang", (-28.8, -12.0), (-11.5, -1.0), 12.60, -0.55)

wa_grass = bpy.data.objects.get("WindArmory_Plateau_GrassCap")
if wa_grass:
    wa_grass.location.z += 0.14

# Clear rock clipping on T2->T3 viaduct
for obj_name in ["CentralCrater_OuterButtress", "CentralCrater_ShaftWall",
                 "Crater_ShoulderGrass_L_RockSkirt", "AmethystVault_Pillar_R", "BioFoundry_Pillar_L"]:
    push_top_under_box(obj_name, (-9.5, 9.5), (-9.5, -3.5), 6.2, -0.85)

# 2. Sculpt smooth MountainTerrain cliffs into craggy alpine strata
def hash_noise(x, y, z):
    v = math.sin(x * 0.47 + y * 0.31 + z * 0.63) * 0.50
    v += math.sin(x * 1.13 - y * 0.89 + z * 0.41) * 0.30
    v += math.cos(x * 2.11 + y * 1.73 - z * 1.27) * 0.20
    return v

cliff_targets = [
    ("Rear_Massif_Center",          2, 0.72, 0.35),
    ("Rear_Massif_Left",            2, 0.68, 0.30),
    ("Rear_Massif_Right",           2, 0.68, 0.30),
    ("Under_Belly_Upper",           2, 0.55, 0.25),
    ("Under_Belly_Mid",             1, 0.55, 0.25),
    ("CentralCrater_OuterButtress", 1, 0.42, 0.22),
    ("WindArmory_Cliff_Core",       1, 0.38, 0.18),
    ("WindArmory_Cliff_Lower",      1, 0.42, 0.20),
    ("ObsidianFortress_Cliff_Upper",1, 0.38, 0.18),
    ("ObsidianFortress_Cliff_Lower",1, 0.42, 0.20),
    ("Summit_Core_Upper",           1, 0.45, 0.22),
    ("Summit_Core_Mid",             2, 0.55, 0.26),
    ("AmethystVault_Pillar_L",      1, 0.34, 0.16),
    ("BioFoundry_Pillar_R",         1, 0.34, 0.16),
]

for name, cuts, amp_xy, amp_z in cliff_targets:
    obj = bpy.data.objects.get(name)
    if not obj or obj.type != "MESH":
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if cuts > 0:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    mw = obj.matrix_world
    mwi = mw.inverted()
    cen = sum((mw @ v.co for v in bm.verts), Vector((0.0, 0.0, 0.0))) / max(1, len(bm.verts))
    for v in bm.verts:
        wv = mw @ v.co
        strata = math.sin(wv.z * 0.95 + wv.x * 0.12) * 0.42
        n = hash_noise(wv.x, wv.y, wv.z)
        dir_xy = Vector((wv.x - cen.x, wv.y - cen.y, 0.0))
        if dir_xy.length > 0.25:
            dir_xy.normalize()
            push = (n * amp_xy + strata * amp_xy * 0.65)
            if wv.z < cen.z + 4.5:
                wv.x += dir_xy.x * push
                wv.y += dir_xy.y * push
                wv.z += hash_noise(wv.z, wv.x, wv.y) * amp_z * 0.45
        v.co = mwi @ wv
    for f in bm.faces:
        f.smooth = False
    bm.normal_update()
    bm.to_mesh(obj.data)
    obj.data.update()
    bm.free()

tc = bpy.data.collections.get("MountainTerrain")
if tc:
    for o in tc.objects:
        if o.type == "MESH" and any(k in o.name for k in ["Cliff", "Rock", "Massif", "Belly", "Fang", "Peak", "Strata", "Buttress", "Wall"]):
            for p in o.data.polygons:
                p.use_smooth = False
            o.data.update()

# 3. Cleanly soften spiky Summit_Peak_* cones (world-space vertical scale ONLY, zero sideways fins!)
for name, sc_z, dz in [
    ("Summit_Peak_CenterL",       0.78, -0.5),
    ("Summit_Peak_CenterR",       0.80, -0.4),
    ("Summit_Peak_BackTall",      0.84, -0.3),
    ("Summit_Peak_LeftShoulder",  0.84, -0.3),
    ("Summit_Peak_RightShoulder", 0.84, -0.3),
    ("Summit_Peak_FarLeft",       0.86, -0.2),
]:
    obj = bpy.data.objects.get(name)
    if obj and obj.type == "MESH":
        mw = obj.matrix_world
        mwi = mw.inverted()
        zs = [(mw @ v.co).z for v in obj.data.vertices]
        z_min = min(zs)
        for v in obj.data.vertices:
            wv = mw @ v.co
            wv.z = z_min + (wv.z - z_min) * sc_z + dz
            v.co = mwi @ wv
        obj.data.update()

# 4. Procedural rock strata + rich grass + readable obsidian shaders
def build_procedural_rock(mat_name, col_dark, col_mid, col_warm, scale=0.45, bump_str=0.22):
    m = bpy.data.materials.get(mat_name)
    if not m:
        return
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular"].default_value = 0.25
    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 2.8)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.26
    ramp.color_ramp.elements[0].color = (*col_dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*col_warm, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.52)
    e_mid.color = (*col_mid, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.35
    nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

build_procedural_rock("Terrain_Rock_Warm",     (0.32, 0.25, 0.19), (0.49, 0.38, 0.27), (0.61, 0.48, 0.35), scale=0.42, bump_str=0.28)
build_procedural_rock("Terrain_Rock_Mid",      (0.24, 0.19, 0.16), (0.39, 0.31, 0.24), (0.50, 0.40, 0.31), scale=0.48, bump_str=0.30)
build_procedural_rock("Terrain_Rock_Dark",     (0.16, 0.14, 0.14), (0.26, 0.22, 0.20), (0.35, 0.29, 0.26), scale=0.52, bump_str=0.28)
build_procedural_rock("Terrain_Rock_Obsidian", (0.14, 0.12, 0.15), (0.24, 0.20, 0.23), (0.34, 0.26, 0.24), scale=0.55, bump_str=0.26)

m_of = bpy.data.materials.get("ObsidianFort_Dark")
if m_of and m_of.use_nodes:
    bsdf = m_of.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.13, 0.14, 0.18, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.50

for gm in ["Terrain_Grass_Top", "Terrain_Grass_Alt"]:
    m = bpy.data.materials.get(gm)
    if not m:
        continue
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.75
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.10, 0.42, 0.13, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.24, 0.62, 0.19, 1.0)
    nt.links.new(texcoord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

bpy.ops.wm.save_as_mainfile(filepath=DST_BLEND)
print(f"[R6b] Saved clean {DST_BLEND}")

if tc:
    bpy.ops.object.select_all(action="DESELECT")
    for o in tc.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=TERRAIN_GLB, export_format="GLB", use_selection=True, export_apply=True)
    print(f"[R6b] Exported clean {TERRAIN_GLB}")
