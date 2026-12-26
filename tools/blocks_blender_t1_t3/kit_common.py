"""Shared Blender 3.4/5.x helpers, geometry primitives, materials, camera auto-framing, and GLB export (R4)."""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Blender 3.4 / 5.x compatibility helpers
# ---------------------------------------------------------------------------
def set_auto_smooth(mesh, enabled: bool = True, angle_deg: float = 35.0):
    if hasattr(mesh, "use_auto_smooth"):
        mesh.use_auto_smooth = enabled
        if hasattr(mesh, "auto_smooth_angle"):
            mesh.auto_smooth_angle = math.radians(angle_deg)


def set_bsdf_input(bsdf, names, value):
    for name in (names if isinstance(names, (list, tuple)) else [names]):
        sock = bsdf.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return sock
    return None


def _load_image_cached(path: str, colorspace: str = "sRGB"):
    key = os.path.abspath(path)
    for img in bpy.data.images:
        if img.filepath == key or bpy.path.abspath(img.filepath) == key:
            return img
    img = bpy.data.images.load(key)
    img.filepath = key
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_material(name: str, tex_set: dict, metallic: float = 0.0,
                      roughness_scale: float = 1.0, specular: float = 0.28,
                      normal_strength: float = 0.75, tint=(1.0, 1.0, 1.0)) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    set_bsdf_input(bsdf, "Metallic", float(metallic))
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], float(specular))

    # Albedo
    alb_node = nt.nodes.new("ShaderNodeTexImage")
    alb_node.location = (-360, 240)
    alb_node.image = _load_image_cached(tex_set["albedo"], "sRGB")
    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 1.0
        mix.inputs["Color2"].default_value = (tint[0], tint[1], tint[2], 1.0)
        mix.location = (-40, 240)
        nt.links.new(alb_node.outputs["Color"], mix.inputs["Color1"])
        nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(alb_node.outputs["Color"], bsdf.inputs["Base Color"])

    # Roughness
    rgh_node = nt.nodes.new("ShaderNodeTexImage")
    rgh_node.location = (-360, -20)
    rgh_node.image = _load_image_cached(tex_set["roughness"], "Non-Color")
    if abs(roughness_scale - 1.0) > 1e-4:
        m = nt.nodes.new("ShaderNodeMath")
        m.operation = "MULTIPLY"
        m.use_clamp = True
        m.inputs[1].default_value = float(roughness_scale)
        m.location = (-40, -20)
        nt.links.new(rgh_node.outputs["Color"], m.inputs[0])
        nt.links.new(m.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        nt.links.new(rgh_node.outputs["Color"], bsdf.inputs["Roughness"])

    # Normal map (skip node graph when strength <= 0 for flat porcelain/enamel)
    if float(normal_strength) > 1e-4:
        nrm_node = nt.nodes.new("ShaderNodeTexImage")
        nrm_node.location = (-360, -280)
        nrm_node.image = _load_image_cached(tex_set["normal"], "Non-Color")
        nrm_map = nt.nodes.new("ShaderNodeNormalMap")
        nrm_map.location = (-40, -280)
        nrm_map.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(nrm_node.outputs["Color"], nrm_map.inputs["Color"])
        nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_emissive_textured_material(name: str, tex_set: dict, strength: float = 1.25,
                                    roughness: float = 0.65) -> bpy.types.Material:
    """Textured emissive material (used for warm amber-to-ivory vertical lantern/shoji gradient)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    alb_node = nt.nodes.new("ShaderNodeTexImage")
    alb_node.location = (-260, 120)
    alb_node.image = _load_image_cached(tex_set["albedo"], "sRGB")
    nt.links.new(alb_node.outputs["Color"], bsdf.inputs["Base Color"])
    em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if em_sock is not None:
        nt.links.new(alb_node.outputs["Color"], em_sock)
    set_bsdf_input(bsdf, "Emission Strength", min(float(strength), 1.65))
    set_bsdf_input(bsdf, "Roughness", float(roughness))
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.16)
    return mat


def make_emissive_material(name: str, rgb_255: tuple, strength: float = 1.45,
                           roughness: float = 0.42) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def s2l(c):
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    lin = (s2l(rgb_255[0]), s2l(rgb_255[1]), s2l(rgb_255[2]), 1.0)
    clamped_strength = min(float(strength), 1.65)
    set_bsdf_input(bsdf, "Base Color", lin)
    set_bsdf_input(bsdf, ["Emission Color", "Emission"], lin)
    set_bsdf_input(bsdf, "Emission Strength", clamped_strength)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.22)
    return mat


def make_solid_material(name: str, rgb_255: tuple, roughness: float = 0.52,
                        metallic: float = 0.0, specular: float = 0.26) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    def s2l(c):
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    lin = (s2l(rgb_255[0]), s2l(rgb_255[1]), s2l(rgb_255[2]), 1.0)
    set_bsdf_input(bsdf, "Base Color", lin)
    set_bsdf_input(bsdf, "Roughness", max(float(roughness), 0.34))
    set_bsdf_input(bsdf, "Metallic", float(metallic))
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], float(specular))
    return mat


# ---------------------------------------------------------------------------
# Scene Reset & Object / UV Helpers
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def apply_box_uv(bm: bmesh.types.BMesh, scale: float = 0.32,
                 skip_mat_indices=None):
    """Uniform triplanar box UV projection in local/world space (skips custom-UV faces)."""
    uv_layer = bm.loops.layers.uv.verify()
    skip = set(skip_mat_indices) if skip_mat_indices else set()
    for face in bm.faces:
        if face.material_index in skip:
            continue
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def _assign_mat(faces, mat_idx: int):
    for f in faces:
        f.material_index = mat_idx


def _mat_index(obj_mats: list, mat) -> int:
    for i, m in enumerate(obj_mats):
        if m == mat:
            return i
    obj_mats.append(mat)
    return len(obj_mats) - 1


def create_mesh_object(name: str, builder_fn, uv_scale: float = 0.34,
                       smooth: bool = False, auto_smooth_deg: float = 35.0,
                       custom_uv_mats=None) -> bpy.types.Object:
    bm = bmesh.new()
    mats = []

    def get_mi(mat):
        return _mat_index(mats, mat)

    builder_fn(bm, get_mi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    skip_idx = set()
    if custom_uv_mats:
        for i, m in enumerate(mats):
            if m in custom_uv_mats:
                skip_idx.add(i)
    apply_box_uv(bm, scale=uv_scale, skip_mat_indices=skip_idx)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for m in mats:
        mesh.materials.append(m)

    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
        set_auto_smooth(mesh, True, auto_smooth_deg)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Clean BMesh Geometry Primitives
# ---------------------------------------------------------------------------
def add_box(bm, center, size, mat_idx: int = 0, rot_euler=(0.0, 0.0, 0.0)):
    sx, sy, sz = size
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    _assign_mat(faces, mat_idx)
    return faces


def add_box_vertical_uv(bm, center, size, mat_idx: int = 0, rot_euler=(0.0, 0.0, 0.0)):
    """Box with explicit [0..1] vertical UV per face (used for gradient shoji/lantern panes)."""
    faces = add_box(bm, center, size, mat_idx=mat_idx, rot_euler=rot_euler)
    uv_layer = bm.loops.layers.uv.verify()
    cz = center[2]
    hz = max(size[2] * 0.5, 1e-4)
    for f in faces:
        for loop in f.loops:
            co = loop.vert.co
            v = max(0.0, min(1.0, (co.z - (cz - hz)) / (2.0 * hz)))
            u = (co.x + co.y) * 0.5 + 0.5
            loop[uv_layer].uv = (u, v)
    return faces


def add_cylinder(bm, center, radius_bottom: float, radius_top: float, height: float,
                 segments: int = 16, mat_idx: int = 0, rot_euler=(0.0, 0.0, 0.0),
                 cap_ends: bool = True):
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    )
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=height,
        matrix=mat,
    )
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    _assign_mat(faces, mat_idx)
    return faces


def add_cylinder_vertical_uv(bm, center, radius_bottom: float, radius_top: float, height: float,
                             segments: int = 12, mat_idx: int = 0, cap_ends: bool = False):
    """Cylinder with explicit [0..1] vertical UV mapping (for lantern paper gradient panes)."""
    faces = add_cylinder(bm, center, radius_bottom, radius_top, height,
                         segments=segments, mat_idx=mat_idx, cap_ends=cap_ends)
    uv_layer = bm.loops.layers.uv.verify()
    cz = center[2]
    hz = max(height * 0.5, 1e-4)
    for f in faces:
        for loop in f.loops:
            co = loop.vert.co
            v = max(0.0, min(1.0, (co.z - (cz - hz)) / (2.0 * hz)))
            u = (math.atan2(co.y - center[1], co.x - center[0]) / (2.0 * math.pi)) + 0.5
            loop[uv_layer].uv = (u, v)
    return faces


def add_aligned_prism(bm, center, radius_bottom: float, radius_top: float, height: float,
                      segments: int = 6, mat_idx: int = 0, phase_rad: float = 0.0):
    """Prism whose vertices start strictly at angle=phase_rad (matches add_hollow_ring exactly!)."""
    cx, cy, cz = center
    hz = height * 0.5
    bot, top = [], []
    for i in range(segments):
        a = phase_rad + (2.0 * math.pi * i) / segments
        ca, sa = math.cos(a), math.sin(a)
        bot.append(bm.verts.new((cx + radius_bottom * ca, cy + radius_bottom * sa, cz - hz)))
        top.append(bm.verts.new((cx + radius_top * ca, cy + radius_top * sa, cz + hz)))
    faces = []
    faces.append(bm.faces.new(top))
    faces.append(bm.faces.new(list(reversed(bot))))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    _assign_mat(faces, mat_idx)
    return faces


def add_flat_dial_disc(bm, center, radius: float, thickness: float,
                       segments: int = 48, mat_idx: int = 0,
                       rot_euler=(math.pi * 0.5, 0.0, 0.0)):
    """Clean planar circular clock dial built from concentric radial quads (zero n-gon pinch artifacts)."""
    xf = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    hz = thickness * 0.5
    inner_r = radius * 0.14
    mid_r = radius * 0.56

    f_in, f_mid, f_out = [], [], []
    b_in, b_out = [], []
    for i in range(segments):
        a = (2.0 * math.pi * i) / segments
        ca, sa = math.cos(a), math.sin(a)
        f_in.append(bm.verts.new(xf @ Vector((inner_r * ca, inner_r * sa, hz))))
        f_mid.append(bm.verts.new(xf @ Vector((mid_r * ca, mid_r * sa, hz))))
        f_out.append(bm.verts.new(xf @ Vector((radius * ca, radius * sa, hz))))
        b_in.append(bm.verts.new(xf @ Vector((inner_r * ca, inner_r * sa, -hz))))
        b_out.append(bm.verts.new(xf @ Vector((radius * ca, radius * sa, -hz))))

    faces = []
    faces.append(bm.faces.new(f_in))
    faces.append(bm.faces.new(list(reversed(b_in))))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append(bm.faces.new((f_in[i], f_in[j], f_mid[j], f_mid[i])))
        faces.append(bm.faces.new((f_mid[i], f_mid[j], f_out[j], f_out[i])))
        faces.append(bm.faces.new((b_out[i], b_out[j], b_in[j], b_in[i])))
        faces.append(bm.faces.new((b_out[i], b_out[j], f_out[j], f_out[i])))
    _assign_mat(faces, mat_idx)
    return faces


def add_hollow_ring(bm, center, outer_r: float, inner_r: float, height: float,
                    segments: int = 24, mat_idx: int = 0, rot_euler=(0.0, 0.0, 0.0)):
    """Closed extruded washer/collar ring with guaranteed outward normals."""
    xf = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    hz = height * 0.5
    top_out, top_in, bot_out, bot_in = [], [], [], []
    for i in range(segments):
        a = (2.0 * math.pi * i) / segments
        ca, sa = math.cos(a), math.sin(a)
        top_out.append(bm.verts.new(xf @ Vector((outer_r * ca, outer_r * sa, hz))))
        top_in.append(bm.verts.new(xf @ Vector((inner_r * ca, inner_r * sa, hz))))
        bot_out.append(bm.verts.new(xf @ Vector((outer_r * ca, outer_r * sa, -hz))))
        bot_in.append(bm.verts.new(xf @ Vector((inner_r * ca, inner_r * sa, -hz))))

    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces.append(bm.faces.new((top_out[i], top_out[j], top_in[j], top_in[i])))
        faces.append(bm.faces.new((bot_in[i], bot_in[j], bot_out[j], bot_out[i])))
        faces.append(bm.faces.new((bot_out[i], bot_out[j], top_out[j], top_out[i])))
        faces.append(bm.faces.new((top_in[i], top_in[j], bot_in[j], bot_in[i])))
    _assign_mat(faces, mat_idx)
    return faces


def add_torus(bm, center, major_r: float, minor_r: float,
              major_seg: int = 28, minor_seg: int = 10,
              mat_idx: int = 0, rot_euler=(0.0, 0.0, 0.0)):
    xf = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    rings = []
    for i in range(major_seg):
        theta = (2.0 * math.pi * i) / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = (2.0 * math.pi * j) / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            x = r * ct
            y = r * st
            z = minor_r * sp
            ring.append(bm.verts.new(xf @ Vector((x, y, z))))
        rings.append(ring)

    faces = []
    for i in range(major_seg):
        i2 = (i + 1) % major_seg
        for j in range(minor_seg):
            j2 = (j + 1) % minor_seg
            faces.append(bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2])))
    _assign_mat(faces, mat_idx)
    return faces


def add_beam_between(bm, p0, p1, width: float, depth: float, mat_idx: int = 0):
    """Rectangular strut connecting exact 3D points p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-4:
        return []
    mid = (v0 + v1) * 0.5
    z_axis = d.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.92 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, 0.0),
        (x_axis.y, y_axis.y, z_axis.y, 0.0),
        (x_axis.z, y_axis.z, z_axis.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    mat = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((width, depth, length, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    _assign_mat(faces, mat_idx)
    return faces


def add_spoke_ring_assembly(bm, center, outer_r: float, inner_r: float,
                            ring_h: float, mast_r: float, num_spokes: int,
                            spoke_w: float, ring_mi: int, spoke_mi: int,
                            segments: int = 28):
    """Halo ring mechanically anchored to a central spire mast via radial strut spokes."""
    cx, cy, cz = center
    add_hollow_ring(bm, center, outer_r, inner_r, ring_h, segments=segments, mat_idx=ring_mi)
    add_cylinder(bm, center, mast_r * 1.45, mast_r * 1.45, ring_h * 1.4,
                 segments=16, mat_idx=spoke_mi)
    for k in range(num_spokes):
        ang = (2.0 * math.pi * k) / num_spokes + math.pi / num_spokes
        p0 = (cx + math.cos(ang) * mast_r * 1.0, cy + math.sin(ang) * mast_r * 1.0, cz)
        p1 = (cx + math.cos(ang) * (inner_r + 0.04), cy + math.sin(ang) * (inner_r + 0.04), cz)
        add_beam_between(bm, p0, p1, spoke_w, spoke_w * 0.9, mat_idx=spoke_mi)


def add_toothed_gear(bm, center, radius: float, thickness: float, teeth: int,
                     mat_idx: int, hub_mat_idx: int, rot_euler=(0.0, 0.0, 0.0)):
    """3D toothed clockwork gear with rim, recessed spokes, hub, and clean quads."""
    xf = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()

    add_hollow_ring(bm, center, radius * 0.88, radius * 0.62, thickness,
                    segments=max(teeth * 2, 24), mat_idx=mat_idx, rot_euler=rot_euler)
    add_cylinder(bm, center, radius * 0.24, radius * 0.24, thickness * 1.25,
                 segments=16, mat_idx=hub_mat_idx, rot_euler=rot_euler)
    for k in range(2):
        a = (math.pi * 0.5) * k
        m = (xf @ Euler((0, 0, a), "XYZ").to_matrix().to_4x4()
             @ Matrix.Diagonal((radius * 1.28, radius * 0.13, thickness * 0.72, 1.0)))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        _assign_mat([f for f in bm.faces if all(v in verts for v in f.verts)], mat_idx)
    tooth_w = (2.0 * math.pi * radius) / (teeth * 2.2)
    tooth_l = radius * 0.22
    for i in range(teeth):
        a = (2.0 * math.pi * i) / teeth
        tx = math.cos(a) * (radius * 0.88 + tooth_l * 0.42)
        ty = math.sin(a) * (radius * 0.88 + tooth_l * 0.42)
        m = (xf @ Matrix.Translation(Vector((tx, ty, 0.0)))
             @ Euler((0, 0, a), "XYZ").to_matrix().to_4x4()
             @ Matrix.Diagonal((tooth_l, tooth_w, thickness * 0.92, 1.0)))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        _assign_mat([f for f in bm.faces if all(v in verts for v in f.verts)], mat_idx)


# ---------------------------------------------------------------------------
# High-Contrast Roblox Blocky Avatar Scale Proxy (~1.82 BU tall, render only)
# ---------------------------------------------------------------------------
def build_avatar_proxy(name: str, location: tuple, yaw_deg: float = 0.0) -> bpy.types.Object:
    m_helmet = make_solid_material("proxy_helmet_white", (246, 246, 242), roughness=0.45)
    m_torso = make_solid_material("proxy_torso_gold", (232, 178, 54), roughness=0.46)
    m_legs = make_solid_material("proxy_legs_slate", (52, 62, 82), roughness=0.55)
    m_visor = make_solid_material("proxy_visor_dark", (28, 32, 42), roughness=0.42)

    def _build(bm, gi):
        mi_h, mi_t, mi_l, mi_v = gi(m_helmet), gi(m_torso), gi(m_legs), gi(m_visor)
        add_box(bm, (-0.15, 0.0, 0.36), (0.26, 0.28, 0.72), mi_l)
        add_box(bm, (0.15, 0.0, 0.36), (0.26, 0.28, 0.72), mi_l)
        add_box(bm, (0.0, 0.0, 1.05), (0.58, 0.30, 0.66), mi_t)
        add_box(bm, (-0.43, 0.0, 1.05), (0.22, 0.26, 0.62), mi_h)
        add_box(bm, (0.43, 0.0, 1.05), (0.22, 0.26, 0.62), mi_h)
        add_box(bm, (0.0, 0.0, 1.60), (0.44, 0.44, 0.44), mi_h)
        add_box(bm, (0.0, -0.225, 1.62), (0.30, 0.04, 0.12), mi_v)

    obj = create_mesh_object(name, _build, uv_scale=0.5, smooth=False)
    obj.location = Vector(location)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    obj["is_proxy"] = True
    return obj


# ---------------------------------------------------------------------------
# Cycles CPU Transparent Render Setup (NO OIDN in Blender 3.4.1)
# ---------------------------------------------------------------------------
def setup_transparent_cycles(scene, width: int = 1280, height: int = 720, samples: int = 32):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.020
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 1
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.sample_clamp_direct = 2.4
    scene.cycles.sample_clamp_indirect = 1.0

    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0


def add_three_point_lighting(scene, sun_energy: float = 2.6, sun_color=(1.0, 0.96, 0.90),
                             sun_rot_deg=(46, 0, 38), world_strength: float = 0.95,
                             world_color=(0.72, 0.80, 0.94), fill_energy: float = 1.05,
                             rim_energy: float = 0.90, back_energy: float = 1.15):
    world = bpy.data.worlds.new("SkyWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (world_color[0], world_color[1], world_color[2], 1.0)
        bg.inputs["Strength"].default_value = float(world_strength)

    def _add_sun(name, energy, color, rot_deg, angle_rad=0.10):
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = float(energy)
        ldata.color = color
        ldata.angle = float(angle_rad)
        lobj = bpy.data.objects.new(name, ldata)
        lobj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        scene.collection.objects.link(lobj)
        return lobj

    _add_sun("KeySun", sun_energy, sun_color, sun_rot_deg, angle_rad=0.14)
    _add_sun("FillSun", fill_energy, (0.86, 0.92, 1.0), (54, 0, -48), angle_rad=0.45)
    _add_sun("BackSun", back_energy, (0.98, 0.92, 0.86), (52, 0, 212), angle_rad=0.35)
    _add_sun("RimSun", rim_energy, (0.94, 0.90, 1.0), (35, 0, 138), angle_rad=0.40)


# ---------------------------------------------------------------------------
# Exact Bounding-Box Camera Auto-Framing (zero cropping guaranteed)
# ---------------------------------------------------------------------------
def _world_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs


def frame_camera_to_objects(cam_obj, target_objs, direction_from_target: tuple,
                            fill_v: float = 0.72, fill_h: float = 0.80,
                            lens_mm: float = 38.0):
    """Places camera looking at true vertex centroid at exact distance so actual geometry fills target fraction."""
    cam_obj.data.lens = float(lens_mm)
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.clip_start = 0.1
    cam_obj.data.clip_end = 250.0

    pts = []
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in target_objs:
        if obj.type != "MESH":
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            wc = mw @ v.co
            pts.append(wc)
            if wc.x < mins.x:
                mins.x = wc.x
            if wc.y < mins.y:
                mins.y = wc.y
            if wc.z < mins.z:
                mins.z = wc.z
            if wc.x > maxs.x:
                maxs.x = wc.x
            if wc.y > maxs.y:
                maxs.y = wc.y
            if wc.z > maxs.z:
                maxs.z = wc.z

    center = (mins + maxs) * 0.5
    d = Vector(direction_from_target).normalized()
    rot_quat = (-d).to_track_quat("-Z", "Y")
    cam_mat = rot_quat.to_matrix()
    right = cam_mat @ Vector((1, 0, 0))
    up = cam_mat @ Vector((0, 1, 0))

    aspect = 16.0 / 9.0
    fov_h = 2.0 * math.atan((cam_obj.data.sensor_width * 0.5) / lens_mm)
    tan_h = math.tan(fov_h * 0.5)
    tan_v = tan_h / aspect

    req_dist = 5.0
    for wc in pts:
        rel = wc - center
        x = abs(rel.dot(right))
        y = abs(rel.dot(up))
        z = rel.dot(d)
        d_needed_v = z + y / (tan_v * fill_v)
        d_needed_h = z + x / (tan_h * fill_h)
        if d_needed_v > req_dist:
            req_dist = d_needed_v
        if d_needed_h > req_dist:
            req_dist = d_needed_h

    cam_obj.location = center + d * req_dist
    cam_obj.rotation_euler = rot_quat.to_euler()
    return req_dist


def aim_camera(cam_obj, location: tuple, target: tuple, lens_mm: float = 42.0):
    cam_obj.data.lens = float(lens_mm)
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.clip_start = 0.1
    cam_obj.data.clip_end = 250.0
    loc = Vector(location)
    tgt = Vector(target)
    direction = (tgt - loc).normalized()
    cam_obj.location = loc
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------------------
# Export Single Modular Piece to GLB & Read Exact Binary Stats
# ---------------------------------------------------------------------------
def inspect_glb_stats(glb_path: str) -> dict:
    """Read exact triangle count and embedded image count straight from the exported GLB binary."""
    import json
    import struct
    with open(glb_path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2:
        raise ValueError(f"Invalid GLB: {glb_path}")
    offset = 12
    jdict = {}
    while offset < len(data):
        clen, ctype = struct.unpack_from("<II", data, offset)
        offset += 8
        chunk = data[offset:offset + clen]
        offset += clen
        if ctype == 0x4E4F534A:
            jdict = json.loads(chunk.decode("utf-8"))
            break
    total_tris = 0
    for mesh in jdict.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                acc = jdict["accessors"][prim["indices"]]
                total_tris += acc["count"] // 3
            else:
                pos_acc = jdict["accessors"][prim["attributes"]["POSITION"]]
                total_tris += pos_acc["count"] // 3
    return {
        "file": os.path.basename(glb_path),
        "triangles": int(total_tris),
        "bytes": int(os.path.getsize(glb_path)),
        "embedded_images": int(len(jdict.get("images", []))),
    }


def export_piece_glb(obj: bpy.types.Object, out_path: str) -> dict:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    kwargs = dict(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    op_props = {p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
    if "export_image_format" in op_props:
        kwargs["export_image_format"] = "AUTO"
    bpy.ops.export_scene.gltf(**kwargs)

    return inspect_glb_stats(out_path)
