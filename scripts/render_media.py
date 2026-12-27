#!/usr/bin/env python3
"""ShieldSlide v4 Blender 5.3.1 EEVEE Next Renderer — Polished Pass (mode: shots).
Fixes:
- Exact joint-pivot Steve rig (pelvis/hip/shoulder pivots, ZERO floating/exploded limbs!)
- Scene 01: Cracked brittle ice bridge with destroy_stage overlays, holes & falling shards; faceted glowing crystals
- Scene 02: Elevated clear FP alpine camera (no terrain clipping!), verified Steve arm + waxed gold shield nose
- Scene 03: Translucent thin cyan wind ring, blazing spark trail, clear full tumbling skeleton, visible ore veins
- Scene 04: Authentic blue tinted translucent water, Steve riding AWAY from blue ice ramp, oak dock + lanterns visible"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parent.parent
TEX_DIR = ROOT / "media" / ".tmp_textures"
RAW_SHOTS_DIR = ROOT / "media" / ".tmp_raw_shots"

TRANSPARENT_KEYS = {"water", "ice_glass", "brittle_0", "brittle_1", "brittle_2", "brittle_3"}


def parse_mode() -> str:
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            return args[0]
    return "shots"


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_blend_mode(mat: bpy.types.Material, blended: bool) -> None:
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED" if blended else "DITHERED"


def setup_compositor_bloom(
    scene: bpy.types.Scene,
    threshold: float = 1.05,
    strength: float = 0.28,
    size: float = 0.56,
) -> None:
    ng = bpy.data.node_groups.new("CompBloom", "CompositorNodeTree")
    scene.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    try:
        gl.inputs["Type"].default_value = "Bloom"
    except Exception:
        gl.inputs["Type"].default_value = "Fog Glow"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = threshold
    gl.inputs["Strength"].default_value = strength
    gl.inputs["Size"].default_value = size
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    out_node = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out_node.inputs["Image"])


def setup_render(
    width: int,
    height: int,
    samples: int,
    world_color: tuple[float, float, float] = (0.015, 0.025, 0.048),
    world_strength: float = 0.16,
    exposure: float = 0.35,
    bloom_threshold: float = 1.05,
    bloom_strength: float = 0.26,
) -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.fps = 30

    eevee = scene.eevee
    eevee.taa_render_samples = samples
    eevee.use_raytracing = True
    eevee.use_shadows = True
    eevee.use_volumetric_shadows = False
    eevee.volumetric_tile_size = "4"
    eevee.volumetric_samples = 24
    eevee.shadow_resolution_scale = 1.0
    if hasattr(eevee, "shadow_pool_size"):
        try:
            eevee.shadow_pool_size = "1024"
        except Exception:
            pass

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = exposure

    world = bpy.data.worlds.new("ShieldSlideWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*world_color, 1.0)
        bg.inputs["Strength"].default_value = world_strength

    setup_compositor_bloom(scene, threshold=bloom_threshold, strength=bloom_strength, size=0.56)


def add_light(
    col: bpy.types.Collection,
    name: str,
    kind: str,
    loc: tuple[float, float, float],
    color: tuple[float, float, float],
    energy: float,
    radius: float = 0.6,
    rot_deg: tuple[float, float, float] | None = None,
    use_shadow: bool = False,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name + "_Data", type=kind)
    ldata.color = color
    ldata.energy = energy
    if hasattr(ldata, "shadow_soft_size"):
        ldata.shadow_soft_size = radius
    if hasattr(ldata, "use_shadow"):
        ldata.use_shadow = use_shadow
    if kind == "SUN" and hasattr(ldata, "angle"):
        ldata.angle = math.radians(4.0)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    if rot_deg is not None:
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(lobj)
    return lobj


def add_camera(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lens: float = 26.0,
    roll_deg: float = 0.0,
) -> bpy.types.Object:
    cdata = bpy.data.cameras.new("Cam_Data")
    cdata.lens = lens
    cdata.clip_start = 0.05
    cdata.clip_end = 250.0
    cobj = bpy.data.objects.new("Camera", cdata)
    cobj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    quat = direction.to_track_quat("-Z", "Y")
    cobj.rotation_euler = quat.to_euler()
    if abs(roll_deg) > 0.01:
        cobj.rotation_euler.rotate_axis("Z", math.radians(roll_deg))
    col.objects.link(cobj)
    bpy.context.scene.camera = cobj
    return cobj


def add_cave_mist(
    col: bpy.types.Collection,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    color: tuple[float, float, float],
    density: float = 0.007,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new("CaveMist_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("CaveMist_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (*color, 1.0)
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = 0.45
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("CaveMist", mesh)
    obj.location = center
    obj.scale = size
    obj.display_type = "WIRE"
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------


def make_block_material(
    name: str,
    tex_name: str,
    roughness: float = 0.86,
    coat: float = 0.0,
    spec: float = 0.42,
    tint: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
    emission_color: tuple[float, float, float] | None = None,
    alpha: float = 1.0,
    ao_factor: float = 0.38,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    set_blend_mode(mat, alpha < 0.99)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.10

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TEX_DIR / f"{tex_name}.png"), check_existing=True)
    tex.interpolation = "Closest"

    col_out = tex.outputs["Color"]
    if tint is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*tint, 1.0)
        nt.links.new(col_out, mix.inputs["A"])
        col_out = mix.outputs["Result"]

    if ao_factor > 0.01:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 0.55
        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        ao_mix.blend_type = "MULTIPLY"
        ao_mix.inputs["Factor"].default_value = ao_factor
        nt.links.new(col_out, ao_mix.inputs["A"])
        nt.links.new(ao.outputs["Color"], ao_mix.inputs["B"])
        col_out = ao_mix.outputs["Result"]

    nt.links.new(col_out, bsdf.inputs["Base Color"])

    if emission_strength > 0.0:
        if emission_color is not None:
            bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        else:
            nt.links.new(col_out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_crack_overlay_mat(stage: int) -> bpy.types.Material:
    mat = bpy.data.materials.new(f"mat_crack_{stage}")
    mat.use_nodes = True
    set_blend_mode(mat, True)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.9
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TEX_DIR / f"destroy_stage_{stage}.png"), check_existing=True)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_mat(
    name: str,
    color: tuple[float, float, float],
    strength: float = 2.0,
    alpha: float = 1.0,
    roughness: float = 0.28,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    set_blend_mode(mat, alpha < 0.99)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ore_material(name: str, tex_name: str, glint_rgb: tuple[float, float, float], strength: float = 2.2) -> bpy.types.Material:
    mat = make_block_material(name, tex_name, roughness=0.68, spec=0.55)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex.outputs["Color"], sep.inputs["Color"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (*glint_rgb, 1.0)
    nt.links.new(sep.outputs["Blue" if "diamond" in tex_name else "Red"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def make_water_material() -> bpy.types.Material:
    """Rich translucent blue Minecraft water with soft natural sheen (no harsh white orb hotspot)."""
    return make_block_material(
        "mat_water", "water_still",
        roughness=0.16, coat=0.45, spec=0.55,
        tint=(0.14, 0.56, 1.0),
        emission_strength=0.16, emission_color=(0.10, 0.44, 0.88),
        alpha=0.60, ao_factor=0.0,
    )


def build_common_materials() -> dict[str, bpy.types.Material]:
    return {
        "stone": make_block_material("mat_stone", "stone", roughness=0.90),
        "deepslate": make_block_material("mat_deepslate", "deepslate", roughness=0.92),
        "deepslate_top": make_block_material("mat_deepslate_top", "deepslate_top", roughness=0.92),
        "cobble": make_block_material("mat_cobble", "cobblestone", roughness=0.90),
        "calcite": make_block_material("mat_calcite", "calcite", roughness=0.72, spec=0.42, tint=(0.94, 0.96, 1.0), emission_strength=0.08, ao_factor=0.22),
        "snow": make_block_material("mat_snow", "snow", roughness=0.72, spec=0.35, tint=(0.90, 0.95, 1.0), emission_strength=0.06, ao_factor=0.22),
        "powder_snow": make_block_material("mat_powder_snow", "powder_snow", roughness=0.78, tint=(0.82, 0.91, 1.0), emission_strength=0.08, ao_factor=0.25),
        "packed_ice": make_block_material("mat_packed_ice", "packed_ice", roughness=0.22, coat=0.55, spec=0.68, tint=(0.82, 0.94, 1.0), emission_strength=0.09, ao_factor=0.24),
        "packed_ice_bricks": make_block_material("mat_packed_ice_bricks", "packed_ice_bricks", roughness=0.25, coat=0.45, tint=(0.78, 0.92, 1.0), ao_factor=0.26),
        "blue_ice": make_block_material("mat_blue_ice", "blue_ice", roughness=0.14, coat=0.80, spec=0.82, tint=(0.70, 0.92, 1.0), emission_strength=0.22, ao_factor=0.18),
        "ice_glass": make_block_material("mat_ice_glass", "ice", roughness=0.14, coat=0.75, alpha=0.66, emission_strength=0.14, ao_factor=0.0),
        "brittle_0": make_block_material("mat_brittle_0", "brittle_ice_0", roughness=0.18, coat=0.65, tint=(0.78, 0.94, 1.0), alpha=0.84, emission_strength=0.14, ao_factor=0.10),
        "brittle_1": make_block_material("mat_brittle_1", "brittle_ice_1", roughness=0.20, coat=0.60, tint=(0.76, 0.92, 1.0), alpha=0.82, emission_strength=0.18, ao_factor=0.10),
        "brittle_2": make_block_material("mat_brittle_2", "brittle_ice_2", roughness=0.22, coat=0.55, tint=(0.72, 0.90, 1.0), alpha=0.80, emission_strength=0.24, ao_factor=0.10),
        "brittle_3": make_block_material("mat_brittle_3", "brittle_ice_3", roughness=0.24, coat=0.50, tint=(0.68, 0.88, 1.0), alpha=0.76, emission_strength=0.30, ao_factor=0.10),
        "water": make_water_material(),
        "oak_planks": make_block_material("mat_oak_planks", "oak_planks", roughness=0.82),
        "oak_log": make_block_material("mat_oak_log", "oak_log", roughness=0.88),
        "spruce_log": make_block_material("mat_spruce_log", "spruce_log", roughness=0.88),
        "spruce_leaves": make_block_material("mat_spruce_leaves", "spruce_leaves", roughness=0.84, tint=(0.40, 0.64, 0.52)),
        "dirt": make_block_material("mat_dirt", "dirt", roughness=0.92),
        "diamond_ore": make_ore_material("mat_diamond_ore", "deepslate_diamond_ore", (0.28, 0.95, 1.0), 2.4),
        "iron_ore": make_ore_material("mat_iron_ore", "deepslate_iron_ore", (1.0, 0.82, 0.56), 1.6),
    }


def create_unit_cube_mesh() -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new("UnitCube")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        for loop in f.loops:
            v = loop.vert.co
            if abs(n.z) > 0.5:
                u, w = v.x + 0.5, v.y + 0.5
            elif abs(n.x) > 0.5:
                u, w = v.y + 0.5, v.z + 0.5
            else:
                u, w = v.x + 0.5, v.z + 0.5
            loop[uv_layer].uv = (u, w)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


class VoxelWorld:
    def __init__(self) -> None:
        self.blocks: dict[tuple[int, int, int], str] = {}

    def set(self, x: int, y: int, z: int, key: str) -> None:
        self.blocks[(x, y, z)] = key

    def fill(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, key_or_fn) -> None:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    k = key_or_fn(x, y, z) if callable(key_or_fn) else key_or_fn
                    if k is None:
                        self.blocks.pop((x, y, z), None)
                    else:
                        self.blocks[(x, y, z)] = k

    def carve_box(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int) -> None:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    self.blocks.pop((x, y, z), None)

    def build(self, col: bpy.types.Collection, cube_mesh: bpy.types.Mesh, mats: dict[str, bpy.types.Material]) -> None:
        single_meshes: dict[str, bpy.types.Mesh] = {}
        neighbors = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
        for (x, y, z), key in self.blocks.items():
            visible = False
            for dx, dy, dz in neighbors:
                nk = self.blocks.get((x + dx, y + dy, z + dz))
                if nk is None or nk in TRANSPARENT_KEYS:
                    visible = True
                    break
            if not visible:
                continue
            if key not in single_meshes:
                m = cube_mesh.copy()
                m.name = f"UnitMesh_{key}"
                m.materials.append(mats[key])
                single_meshes[key] = m
            obj = bpy.data.objects.new(f"b_{x}_{y}_{z}", single_meshes[key])
            obj.location = (x + 0.5, y + 0.5, z + 0.5)
            col.objects.link(obj)


# ---------------------------------------------------------------------------
# Authentic 3D Props, Joint-Pivoted Steve Rig & Skeleton Rig
# ---------------------------------------------------------------------------


def make_uv_box(
    name: str,
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    face_rects: dict[str, tuple[int, int, int, int]],
    tex_w: float = 64.0,
    tex_h: float = 64.0,
    pivot_offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    ox, oy, oz = pivot_offset
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    v = [
        bm.verts.new((-sx + ox, -sy + oy, -sz + oz)),  # 0
        bm.verts.new((sx + ox, -sy + oy, -sz + oz)),   # 1
        bm.verts.new((sx + ox, sy + oy, -sz + oz)),    # 2
        bm.verts.new((-sx + ox, sy + oy, -sz + oz)),   # 3
        bm.verts.new((-sx + ox, -sy + oy, sz + oz)),   # 4
        bm.verts.new((sx + ox, -sy + oy, sz + oz)),    # 5
        bm.verts.new((sx + ox, sy + oy, sz + oz)),     # 6
        bm.verts.new((-sx + ox, sy + oy, sz + oz)),    # 7
    ]

    def uv_quad(rect: tuple[int, int, int, int], flip_u: bool = False):
        x0, y0, x1, y1 = rect
        u0, u1 = (x1 / tex_w, x0 / tex_w) if flip_u else (x0 / tex_w, x1 / tex_w)
        v0, v1 = 1.0 - y1 / tex_h, 1.0 - y0 / tex_h
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]

    # MC character forward = +Y (face points toward +Y), back = -Y
    # For side quads, flip_u=True places the face-adjacent cheek edge at +Y (front) and hair/back edge at -Y!
    faces = [
        ((2, 3, 7, 6), face_rects["front"], False),   # +Y faces forward
        ((0, 1, 5, 4), face_rects["back"], False),    # -Y back
        ((3, 0, 4, 7), face_rects["right"], True),    # -X right
        ((1, 2, 6, 5), face_rects["left"], True),     # +X left
        ((4, 5, 6, 7), face_rects["top"], False),     # +Z top
        ((3, 2, 1, 0), face_rects["bottom"], False),  # -Z bottom
    ]
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for idxs, rect, flip_u in faces:
        f = bm.faces.new([v[i] for i in idxs])
        for loop, uv in zip(f.loops, uv_quad(rect, flip_u=flip_u)):
            loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return bpy.data.objects.new(name, mesh)


def make_skin_mat(name: str, tex_file: str, emission_boost: float = 0.20) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    set_blend_mode(mat, False)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.85
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TEX_DIR / tex_file), check_existing=True)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emission_boost > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_boost
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_3d_shield(
    col: bpy.types.Collection,
    parent: bpy.types.Object | None,
    name: str,
    banner: bool = True,
    waxed: bool = False,
) -> bpy.types.Object:
    """Crisp horizontal Minecraft surfboard shield (forward along +Y, top face at +Z = 0.11)."""
    pivot = bpy.data.objects.new(name, None)
    if parent is not None:
        pivot.parent = parent
    col.objects.link(pivot)

    w, l, h = 0.78, 1.38, 0.095
    wood_mat = make_block_material(name + "_Wood", "oak_planks", roughness=0.78, ao_factor=0.15)
    rim_mat = (
        make_emissive_mat(name + "_GoldRim", (1.0, 0.78, 0.22), strength=0.72, roughness=0.25)
        if waxed
        else make_emissive_mat(name + "_IronRim", (0.62, 0.70, 0.82), strength=0.14, roughness=0.35)
    )
    face_mat = (
        make_block_material(name + "_BannerFace", "shield_banner_glacier", roughness=0.40, coat=0.40, emission_strength=0.18, ao_factor=0.08)
        if banner
        else make_block_material(name + "_PlainFace", "oak_planks", roughness=0.68, ao_factor=0.12)
    )

    board = bpy.data.objects.new(name + "_Board", create_unit_cube_mesh())
    board.scale = (w, l, h)
    board.location = (0.0, 0.0, h * 0.5)
    board.data.materials.append(wood_mat)
    board.parent = pivot
    col.objects.link(board)

    plate = bpy.data.objects.new(name + "_BannerPlate", create_unit_cube_mesh())
    plate.scale = (w * 0.84, l * 0.86, 0.025)
    plate.location = (0.0, 0.0, h + 0.01)
    plate.data.materials.append(face_mat)
    plate.parent = pivot
    col.objects.link(plate)

    for sx, sy, px, py in (
        (w + 0.09, 0.095, 0.0, l * 0.5),
        (w + 0.09, 0.095, 0.0, -l * 0.5),
        (0.095, l + 0.09, w * 0.5, 0.0),
        (0.095, l + 0.09, -w * 0.5, 0.0),
    ):
        bar = bpy.data.objects.new(f"{name}_Rim", create_unit_cube_mesh())
        bar.scale = (sx, sy, h + 0.045)
        bar.location = (px, py, h * 0.5 + 0.012)
        bar.data.materials.append(rim_mat)
        bar.parent = pivot
        col.objects.link(bar)

    return pivot


def build_steve_surfer(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    yaw_deg: float = 0.0,
    slope_pitch_deg: float = 0.0,
    carve_roll_deg: float = 0.0,
    spin_deg: float = 0.0,
    banner: bool = True,
    waxed: bool = False,
    stance_yaw: float = -38.0,
    lean_forward_deg: float = 12.0,
) -> bpy.types.Object:
    """Anatomically joint-pivoted Minecraft Steve standing solidly ON his surfing shield.
    Every single limb rotates around its EXACT hip/shoulder/neck joint — ZERO floating gaps!"""
    root = bpy.data.objects.new("SteveSurfer", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(
        (math.radians(slope_pitch_deg), math.radians(carve_roll_deg), math.radians(yaw_deg)),
        "XYZ",
    )
    col.objects.link(root)

    shield = build_3d_shield(col, root, "SurfShield", banner=banner, waxed=waxed)
    if abs(spin_deg) > 0.01:
        shield.rotation_euler = Euler((0.0, 0.0, math.radians(spin_deg)), "XYZ")

    skin = make_skin_mat("SteveSkinMat", "steve.png", emission_boost=0.22)
    s = 1.0 / 16.0  # 1 MC pixel = 0.0625 m

    # Pelvis joint = EXACT hip height so bent legs touch top of shield (z=0.115)!
    pelvis = bpy.data.objects.new("StevePelvis", None)
    pelvis.location = (0.0, 0.0, 0.11 + 11.15 * s)
    pelvis.rotation_euler = Euler((0.0, 0.0, math.radians(stance_yaw + spin_deg * 0.65)), "XYZ")
    pelvis.parent = root
    col.objects.link(pelvis)

    # Legs hang DOWNWARD from pelvis joint (pivot_offset = (0, 0, -6*s))
    leg_r = make_uv_box(
        "LegR", (4 * s, 4 * s, 12 * s), skin,
        {"front": (4, 20, 8, 32), "back": (12, 20, 16, 32), "right": (0, 20, 4, 32), "left": (8, 20, 12, 32), "top": (4, 16, 8, 20), "bottom": (8, 16, 12, 20)},
        pivot_offset=(0.0, 0.0, -6 * s),
    )
    leg_r.location = (-2.05 * s, 0.0, 0.0)
    leg_r.rotation_euler = Euler((math.radians(20.0), 0.0, 0.0), "XYZ")
    leg_r.parent = pelvis
    col.objects.link(leg_r)

    leg_l = make_uv_box(
        "LegL", (4 * s, 4 * s, 12 * s), skin,
        {"front": (20, 52, 24, 64), "back": (28, 52, 32, 64), "right": (16, 52, 20, 64), "left": (24, 52, 28, 64), "top": (20, 48, 24, 52), "bottom": (24, 48, 28, 52)},
        pivot_offset=(0.0, 0.0, -6 * s),
    )
    leg_l.location = (2.05 * s, 0.0, 0.0)
    leg_l.rotation_euler = Euler((math.radians(-20.0), 0.0, 0.0), "XYZ")
    leg_l.parent = pelvis
    col.objects.link(leg_l)

    # Torso rises UPWARD from pelvis joint (pivot_offset = (0, 0, +6*s))
    torso = make_uv_box(
        "Torso", (8 * s, 4 * s, 12 * s), skin,
        {"front": (20, 20, 28, 32), "back": (32, 20, 40, 32), "right": (16, 20, 20, 32), "left": (28, 20, 32, 32), "top": (20, 16, 28, 20), "bottom": (28, 16, 36, 20)},
        pivot_offset=(0.0, 0.0, 6 * s),
    )
    torso.location = (0.0, 0.0, -0.4 * s)
    torso.rotation_euler = Euler((math.radians(lean_forward_deg), math.radians(carve_roll_deg * 0.35), 0.0), "XYZ")
    torso.parent = pelvis
    col.objects.link(torso)

    # Head sits directly atop torso neck joint (0, 0, 11.8*s) looking forward along +Y!
    head = make_uv_box(
        "Head", (8 * s, 8 * s, 8 * s), skin,
        {"front": (8, 8, 16, 16), "back": (24, 8, 32, 16), "right": (0, 8, 8, 16), "left": (16, 8, 24, 16), "top": (8, 0, 16, 8), "bottom": (16, 0, 24, 8)},
        pivot_offset=(0.0, 0.0, 4 * s),
    )
    head.location = (0.0, 0.0, 11.6 * s)
    head.rotation_euler = Euler((math.radians(-8.0), 0.0, math.radians(-stance_yaw * 0.85 - spin_deg * 0.45)), "XYZ")
    head.parent = torso
    col.objects.link(head)

    # Arms hang from EXACT top shoulder joints (±5.8*s, 0, 10.6*s) with pivot at shoulder!
    arm_r = make_uv_box(
        "ArmR", (4 * s, 4 * s, 12 * s), skin,
        {"front": (44, 20, 48, 32), "back": (52, 20, 56, 32), "right": (40, 20, 44, 32), "left": (48, 20, 52, 32), "top": (44, 16, 48, 20), "bottom": (48, 16, 52, 20)},
        pivot_offset=(0.0, 0.0, -5.2 * s),
    )
    arm_r.location = (-5.7 * s, 0.0, 10.4 * s)
    arm_r.rotation_euler = Euler((math.radians(-18.0), math.radians(-52.0), math.radians(10.0)), "XYZ")
    arm_r.parent = torso
    col.objects.link(arm_r)

    arm_l = make_uv_box(
        "ArmL", (4 * s, 4 * s, 12 * s), skin,
        {"front": (36, 52, 40, 64), "back": (44, 52, 48, 64), "right": (32, 52, 36, 64), "left": (40, 52, 44, 64), "top": (36, 48, 40, 52), "bottom": (40, 48, 44, 52)},
        pivot_offset=(0.0, 0.0, -5.2 * s),
    )
    arm_l.location = (5.7 * s, 0.0, 10.4 * s)
    arm_l.rotation_euler = Euler((math.radians(22.0), math.radians(56.0), math.radians(-10.0)), "XYZ")
    arm_l.parent = torso
    col.objects.link(arm_l)

    return root


def build_skeleton_tumbling(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
) -> bpy.types.Object:
    """Anatomically connected tumbling Minecraft Skeleton (skeleton.png 64x32)."""
    root = bpy.data.objects.new("SkeletonBowl", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)

    mat = make_skin_mat("SkeletonMat", "skeleton.png", emission_boost=0.30)
    s = 1.0 / 16.0
    tw, th = 64.0, 32.0

    torso = make_uv_box(
        "SkelTorso", (8 * s, 4 * s, 12 * s), mat,
        {"front": (20, 20, 28, 32), "back": (32, 20, 40, 32), "right": (16, 20, 20, 32), "left": (28, 20, 32, 32), "top": (20, 16, 28, 20), "bottom": (28, 16, 36, 20)},
        tw, th, pivot_offset=(0.0, 0.0, 6 * s),
    )
    torso.parent = root
    col.objects.link(torso)

    head = make_uv_box(
        "SkelHead", (8 * s, 8 * s, 8 * s), mat,
        {"front": (8, 8, 16, 16), "back": (24, 8, 32, 16), "right": (0, 8, 8, 16), "left": (16, 8, 24, 16), "top": (8, 0, 16, 8), "bottom": (16, 0, 24, 8)},
        tw, th, pivot_offset=(0.0, 0.0, 4 * s),
    )
    head.location = (0.0, 0.0, 11.8 * s)
    head.rotation_euler = Euler((math.radians(-18.0), math.radians(12.0), math.radians(24.0)), "XYZ")
    head.parent = torso
    col.objects.link(head)

    for nm, lx, rx in (("SkelLegL", 2.0 * s, 36), ("SkelLegR", -2.0 * s, -42)):
        leg = make_uv_box(
            nm, (2 * s, 2 * s, 12 * s), mat,
            {"front": (2, 18, 4, 30), "back": (6, 18, 8, 30), "right": (0, 18, 2, 30), "left": (4, 18, 6, 30), "top": (2, 16, 4, 18), "bottom": (4, 16, 6, 18)},
            tw, th, pivot_offset=(0.0, 0.0, -6 * s),
        )
        leg.location = (lx, 0.0, 0.2 * s)
        leg.rotation_euler = Euler((math.radians(rx), 0.0, 0.0), "XYZ")
        leg.parent = torso
        col.objects.link(leg)

    for nm, lx, ry in (("SkelArmL", 5.0 * s, 112), ("SkelArmR", -5.0 * s, -125)):
        arm = make_uv_box(
            nm, (2 * s, 2 * s, 12 * s), mat,
            {"front": (42, 18, 44, 30), "back": (46, 18, 48, 30), "right": (40, 18, 42, 30), "left": (44, 18, 46, 30), "top": (42, 16, 44, 18), "bottom": (44, 16, 46, 18)},
            tw, th, pivot_offset=(0.0, 0.0, -5 * s),
        )
        arm.location = (lx, 0.0, 10.6 * s)
        arm.rotation_euler = Euler((math.radians(24.0), math.radians(ry), 0.0), "XYZ")
        arm.parent = torso
        col.objects.link(arm)
    return root


def build_steve_fp_arm(col: bpy.types.Collection, name: str = "SteveFPArm") -> bpy.types.Object:
    """Verified EchoTap FP right arm UV mapping: skin hand at +X (y=32), cyan sleeve at -X (y=20)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    hx, hy, hz = 0.85, 0.145, 0.145
    verts = [
        bm.verts.new((-hx, -hy, -hz)),  # 0 shoulder (sleeve y=20)
        bm.verts.new((-hx, hy, -hz)),
        bm.verts.new((-hx, hy, hz)),
        bm.verts.new((-hx, -hy, hz)),
        bm.verts.new((0.0, -hy, -hz)),  # 4 wrist/hand (skin y=32)
        bm.verts.new((0.0, hy, -hz)),
        bm.verts.new((0.0, hy, hz)),
        bm.verts.new((0.0, -hy, hz)),
    ]

    def r_uv(x0, y0, x1, y1):
        return [
            (x0 / 64.0, 1.0 - y1 / 64.0),
            (x1 / 64.0, 1.0 - y1 / 64.0),
            (x1 / 64.0, 1.0 - y0 / 64.0),
            (x0 / 64.0, 1.0 - y0 / 64.0),
        ]

    def side_uv(x0, y0, x1, y1):
        return [
            (x0 / 64.0, 1.0 - y0 / 64.0),  # shoulder -> sleeve (y=20)
            (x1 / 64.0, 1.0 - y0 / 64.0),
            (x1 / 64.0, 1.0 - y1 / 64.0),  # wrist -> skin hand (y=32)
            (x0 / 64.0, 1.0 - y1 / 64.0),
        ]

    face_defs = [
        ((0, 3, 2, 1), r_uv(44, 16, 48, 20)),
        ((4, 5, 6, 7), r_uv(48, 16, 52, 20)),
        ((1, 2, 6, 5), side_uv(44, 20, 48, 32)),
        ((3, 0, 4, 7), side_uv(52, 20, 56, 32)),
        ((2, 3, 7, 6), side_uv(48, 20, 52, 32)),
        ((0, 1, 5, 4), side_uv(40, 20, 44, 32)),
    ]
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for idxs, uvs in face_defs:
        f = bm.faces.new([verts[i] for i in idxs])
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(make_skin_mat(name + "_Mat", "steve.png", emission_boost=0.22))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_crystal_cluster(col: bpy.types.Collection, loc: tuple[float, float, float], scale: float = 1.0, seed: int = 1) -> None:
    """Faceted glowing Deep Freeze ice crystal shard cluster."""
    rng = random.Random(seed)
    mat = make_emissive_mat("CrystalShardMat", (0.34, 0.88, 1.0), strength=2.2, alpha=0.82, roughness=0.08)
    for i in range(4):
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.22 * scale, radius2=0.03 * scale, depth=(0.9 + rng.random() * 0.8) * scale, location=loc)
        shard = bpy.context.active_object
        shard.name = f"IceShard_{seed}_{i}"
        shard.rotation_euler = Euler((math.radians(rng.uniform(-32, 32)), math.radians(rng.uniform(-32, 32)), math.radians(rng.uniform(0, 180))), "XYZ")
        shard.location = Vector(loc) + Vector((rng.uniform(-0.22, 0.22) * scale, rng.uniform(-0.22, 0.22) * scale, 0.35 * scale))
        shard.data.materials.append(mat)


def add_crack_overlay(col: bpy.types.Collection, x: int, y: int, z_top: float, stage: int) -> None:
    mesh = bpy.data.meshes.new(f"Crack_{x}_{y}")
    bm = bmesh.new()
    v0 = bm.verts.new((-0.5, -0.5, 0.0))
    v1 = bm.verts.new((0.5, -0.5, 0.0))
    v2 = bm.verts.new((0.5, 0.5, 0.0))
    v3 = bm.verts.new((-0.5, 0.5, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, coords in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = coords
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(make_crack_overlay_mat(stage))
    obj = bpy.data.objects.new(f"CrackOverlay_{x}_{y}", mesh)
    obj.location = (x + 0.5, y + 0.5, z_top + 0.015)
    col.objects.link(obj)


def add_wall_torch(col: bpy.types.Collection, loc: tuple[float, float, float], rot_deg: tuple[float, float, float] = (0, 0, 0)) -> None:
    stick_mat = make_emissive_mat("TorchStick", (0.36, 0.24, 0.12), strength=0.05)
    flame_mat = make_emissive_mat("TorchFlame", (1.0, 0.68, 0.18), strength=4.2)
    p = bpy.data.objects.new("TorchPivot", None)
    p.location = Vector(loc)
    p.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(p)
    stick = bpy.data.objects.new("TorchStick", create_unit_cube_mesh())
    stick.scale = (0.125, 0.125, 0.62)
    stick.location = (0, 0, 0.31)
    stick.data.materials.append(stick_mat)
    stick.parent = p
    col.objects.link(stick)
    flame = bpy.data.objects.new("TorchFlame", create_unit_cube_mesh())
    flame.scale = (0.15, 0.15, 0.16)
    flame.location = (0, 0, 0.66)
    flame.data.materials.append(flame_mat)
    flame.parent = p
    col.objects.link(flame)
    add_light(col, "TorchLight", "POINT", (loc[0], loc[1], loc[2] + 0.8), (1.0, 0.66, 0.28), energy=110.0, radius=0.55, use_shadow=False)


def add_hanging_lantern(col: bpy.types.Collection, loc: tuple[float, float, float], tint=(1.0, 0.72, 0.34), energy=140.0) -> None:
    frame_mat = make_emissive_mat("LanternFrame", (0.18, 0.22, 0.26), strength=0.05)
    core_mat = make_emissive_mat("LanternCore", tint, strength=4.4)
    x, y, z = loc
    chain = bpy.data.objects.new("Chain", create_unit_cube_mesh())
    chain.scale = (0.06, 0.06, 0.8)
    chain.location = (x, y, z + 0.6)
    chain.data.materials.append(frame_mat)
    col.objects.link(chain)
    core = bpy.data.objects.new("LanternCore", create_unit_cube_mesh())
    core.scale = (0.34, 0.34, 0.42)
    core.location = (x, y, z)
    core.data.materials.append(core_mat)
    col.objects.link(core)
    for oz in (0.22, -0.22):
        cap = bpy.data.objects.new("LanternCap", create_unit_cube_mesh())
        cap.scale = (0.42, 0.42, 0.08)
        cap.location = (x, y, z + oz)
        cap.data.materials.append(frame_mat)
        col.objects.link(cap)
    add_light(col, "LanternGlow", "POINT", (x, y, z - 0.1), tint, energy=energy, radius=0.65, use_shadow=False)


def add_post_lantern(col: bpy.types.Collection, loc: tuple[float, float, float], tint=(1.0, 0.72, 0.32), energy=115.0) -> None:
    """Warm glowing Minecraft lantern resting cleanly ON TOP of a wooden dock post (no chain)."""
    frame_mat = make_emissive_mat("PostLanternFrame", (0.18, 0.22, 0.26), strength=0.06)
    core_mat = make_emissive_mat("PostLanternCore", tint, strength=4.8)
    x, y, z = loc
    core = bpy.data.objects.new("PostLanternCore", create_unit_cube_mesh())
    core.scale = (0.42, 0.42, 0.50)
    core.location = (x, y, z)
    core.data.materials.append(core_mat)
    col.objects.link(core)
    for oz in (0.26, -0.26):
        cap = bpy.data.objects.new("PostLanternCap", create_unit_cube_mesh())
        cap.scale = (0.50, 0.50, 0.09)
        cap.location = (x, y, z + oz)
        cap.data.materials.append(frame_mat)
        col.objects.link(cap)
    lo = add_light(col, "PostLanternGlow", "POINT", (x, y, z + 0.15), tint, energy=energy, radius=0.25, use_shadow=False)
    if hasattr(lo.data, "specular_factor"):
        lo.data.specular_factor = 0.22


def add_icicle(col: bpy.types.Collection, x: float, y: float, z_top: float, length: int, mats: dict[str, bpy.types.Material]) -> None:
    for i in range(length):
        t = 1.0 - (i / max(1, length))
        w = max(0.18, 0.52 * t)
        obj = bpy.data.objects.new("Icicle", create_unit_cube_mesh())
        obj.scale = (w, w, 0.90)
        obj.location = (x, y, z_top - i - 0.45)
        obj.data.materials.append(mats["ice_glass"])
        col.objects.link(obj)


def add_particle_cubes(
    col: bpy.types.Collection,
    origin: tuple[float, float, float],
    dir_vec: tuple[float, float, float],
    count: int,
    mat: bpy.types.Material,
    size_range: tuple[float, float],
    spread: float,
    length: float,
    seed: int,
    lift: float = 0.35,
    streak: bool = False,
) -> None:
    rng = random.Random(seed)
    dv = Vector(dir_vec).normalized()
    side = dv.cross(Vector((0, 0, 1)))
    side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
    base_mesh = create_unit_cube_mesh()
    base_mesh.materials.append(mat)
    for i in range(count):
        t = rng.random()
        dist = t * length
        s_off = rng.uniform(-spread, spread) * (0.28 + t * 0.95)
        z_off = t * lift * rng.uniform(0.25, 1.35) + rng.uniform(-0.05, 0.14)
        sz = rng.uniform(*size_range) * (1.12 - t * 0.48)
        obj = bpy.data.objects.new(f"P_{i}", base_mesh)
        obj.location = Vector(origin) + dv * dist + side * s_off + Vector((0, 0, z_off))
        if streak:
            obj.scale = (sz * 0.65, sz * 3.4, sz * 0.65)
            obj.rotation_euler = dv.to_track_quat("Y", "Z").to_euler()
        else:
            obj.scale = (sz, sz, sz)
            obj.rotation_euler = Euler((rng.uniform(0, 3.1), rng.uniform(0, 3.1), rng.uniform(0, 3.1)), "XYZ")
        col.objects.link(obj)


def add_spruce_tree(world: VoxelWorld, x: int, y: int, z_base: int, height: int = 8) -> None:
    for dz in range(height):
        world.set(x, y, z_base + dz, "spruce_log")
    for layer in range(3, height + 2):
        r = 2 if layer in (3, 4, 6) else (1 if layer in (5, 7, 8) else 0)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if abs(dx) == r and abs(dy) == r and r >= 2:
                    continue
                if dx == 0 and dy == 0 and layer < height:
                    continue
                world.set(x + dx, y + dy, z_base + layer, "spruce_leaves")
                if layer >= height - 1 or (abs(dx) + abs(dy) == r and (dx + dy + layer) % 2 == 0):
                    world.set(x + dx, y + dy, z_base + layer + 1, "snow")


# ---------------------------------------------------------------------------
# Scene 1: 26.4 Deep Freeze Ice Cave — Cracked Brittle Ice Bridge
# ---------------------------------------------------------------------------


def render_shot_01_deep_freeze(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.018, 0.052, 0.11), world_strength=0.22, exposure=0.40, bloom_threshold=1.0, bloom_strength=0.28)
    col = bpy.context.scene.collection
    mats = build_common_materials()
    cube = create_unit_cube_mesh()
    w = VoxelWorld()

    for x in range(-12, 13):
        for y in range(-8, 28):
            arch_h = 11 - int(abs(x) * 0.40) + int(math.sin(y * 0.35 + x * 0.22) * 0.9)
            w.set(x, y, -4, "blue_ice" if (x + y) % 3 == 0 else "packed_ice")
            if abs(x) >= 9 + int(math.sin(y * 0.35) * 1.1):
                for z in range(-3, arch_h + 1):
                    blk = "calcite" if (x + y + z) % 3 == 0 else ("blue_ice" if z < 2 else "packed_ice")
                    w.set(x, y, z, blk)
            w.set(x, y, arch_h, "packed_ice_bricks" if y % 4 == 0 else "packed_ice")
            w.set(x, y, arch_h + 1, "deepslate")
            if 6 <= abs(x) <= 9:
                lz = 0 if x > 0 else 1
                w.set(x, y, lz, "calcite" if (x + y) % 2 == 0 else "packed_ice")
                w.set(x, y, lz - 1, "blue_ice")
    for x in range(-12, 13):
        for z in range(-4, 13):
            w.set(x, 28, z, "blue_ice" if z < 3 else "packed_ice")

    # Sweeping Brittle Ice bridge with unmistakable shattered gap behind Steve!
    shattered = {(0, 3), (1, 4), (-1, 2), (0, 2), (1, 2), (0, 5)}
    cracked_overlays = []
    for y in range(-2, 22):
        cx = int(round(math.sin(y * 0.14) * 1.1))
        for dx in range(-2, 3):
            bx = cx + dx
            if (bx, y) in shattered:
                continue
            if y < 6:
                blk = "brittle_3" if abs(dx) <= 1 else "brittle_2"
                if abs(dx) <= 1:
                    cracked_overlays.append((bx, y, 8 if y < 4 else 6))
            elif y < 9:
                blk = "brittle_2" if abs(dx) <= 1 else "brittle_1"
                if abs(dx) <= 1:
                    cracked_overlays.append((bx, y, 4))
            else:
                blk = "brittle_0" if abs(dx) <= 1 else "ice_glass"
            w.set(bx, y, 0, blk)

    w.build(col, cube, mats)

    # Explicit dark fracture cracks on brittle ice blocks behind Steve!
    for bx, by, stg in cracked_overlays:
        add_crack_overlay(col, bx, by, 1.0, stg)

    # Faceted glowing crystal clusters (NO ugly rectangular white monoliths!)
    for cx, cy, cz, sc, sd in [(-6.8, 7.5, 2.0, 1.25, 1), (-6.8, 15.0, 2.0, 1.45, 2), (6.8, 6.5, 1.0, 1.2, 3), (6.8, 15.5, 1.0, 1.35, 4), (-5.5, 21.5, 2.0, 1.5, 5)]:
        add_crystal_cluster(col, (cx, cy, cz), scale=sc, seed=sd)

    rng = random.Random(2641)
    for _ in range(26):
        ix = rng.randint(-8, 8)
        iy = rng.randint(2, 24)
        top_z = 11 - int(abs(ix) * 0.40) - 0.05
        add_icicle(col, ix + 0.5, iy + 0.5, top_z, rng.randint(2, 4), mats)

    add_hanging_lantern(col, (-4.6, 10.5, 5.6), energy=150.0)
    add_hanging_lantern(col, (4.8, 18.0, 5.8), energy=140.0)
    add_cave_mist(col, (0.0, 12.0, 3.8), (22.0, 30.0, 14.0), (0.34, 0.78, 1.0), density=0.008)

    add_light(col, "ChasmGlow1", "POINT", (0.0, 3.5, -2.2), (0.24, 0.85, 1.0), energy=290.0, radius=3.0, use_shadow=False)
    add_light(col, "ChasmGlow2", "POINT", (0.0, 14.0, -2.2), (0.22, 0.82, 1.0), energy=200.0, radius=3.0, use_shadow=False)
    add_light(col, "KeyIce", "AREA", (-5.5, 11.5, 7.6), (0.80, 0.94, 1.0), energy=380.0, radius=3.5, rot_deg=(48, 0, -28), use_shadow=True)
    add_light(col, "WarmRim", "POINT", (3.6, 8.2, 2.8), (1.0, 0.76, 0.45), energy=110.0, radius=1.2, use_shadow=False)

    # Steve carving cleanly ABOVE bridge surface (z = 1.05!)
    build_steve_surfer(col, loc=(0.85, 8.3, 1.05), yaw_deg=-12.0, slope_pitch_deg=4.0, carve_roll_deg=-11.0, banner=True, waxed=False)

    # Subtle wispy frost puffs behind tail edge + falling blue ice chunks into chasm!
    frost_mat = make_emissive_mat("FrostSpray", (0.86, 0.97, 1.0), strength=0.45, alpha=0.80)
    shard_mat = make_emissive_mat("IceShard", (0.48, 0.86, 1.0), strength=0.95, alpha=0.86)
    add_particle_cubes(col, (0.95, 7.45, 1.15), (-0.15, -1.0, 0.08), 26, frost_mat, (0.05, 0.13), 0.55, 3.0, seed=11, lift=0.55)
    add_particle_cubes(col, (0.45, 3.6, 0.55), (0.0, -0.35, -1.0), 18, shard_mat, (0.12, 0.24), 1.15, 2.4, seed=12, lift=-0.4)

    add_camera(col, loc=(-3.6, 0.4, 3.35), target=(0.65, 8.2, 1.75), lens=26.0, roll_deg=-4.0)
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Scene 2: Frozen Peak Powder Snow Glide (1st-Person POV + Waxed Shield)
# ---------------------------------------------------------------------------


def render_shot_02_frozen_peak(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.05, 0.13, 0.34), world_strength=0.58, exposure=0.22, bloom_threshold=1.02, bloom_strength=0.26)
    col = bpy.context.scene.collection
    mats = build_common_materials()
    cube = create_unit_cube_mesh()
    w = VoxelWorld()

    # Sweeping alpine Frozen Peak downhill slope descending steeply along +Y
    for x in range(-18, 19):
        for y in range(-4, 42):
            slope_z = 11.0 - y * 0.36
            bank = (x * x) * 0.026
            noise = math.sin(x * 0.32 + y * 0.18) * 0.32
            z_top = int(round(slope_z + bank + noise))
            if abs(x) <= 3 and 0 <= y <= 26:
                top_blk = "powder_snow" if (x + y) % 2 == 0 else "snow"
            elif abs(x) >= 11:
                top_blk = "packed_ice" if (x + y) % 3 == 0 else "snow"
            else:
                top_blk = "snow"
            w.set(x, y, z_top, top_blk)
            w.set(x, y, z_top - 1, "packed_ice" if abs(x) >= 8 else "snow")
            w.set(x, y, z_top - 2, "stone")

    # Distant cozy alpine spruce lodge with glowing lanterns at bottom curve
    lx, ly, lz = 5, 29, 1
    w.fill(lx - 2, lx + 2, ly - 2, ly + 2, lz, lz + 3, "oak_planks")
    w.fill(lx - 3, lx + 3, ly - 3, ly + 3, lz + 4, lz + 4, "snow")
    w.carve_box(lx - 1, lx + 1, ly - 2, ly - 2, lz + 1, lz + 2)

    for tx, ty in [(-8, 11), (-10, 19), (-7, 27), (8, 9), (10, 17), (11, 24), (-4, 34), (2, 36)]:
        tz = int(round(11.0 - ty * 0.36 + (tx * tx) * 0.026))
        add_spruce_tree(w, tx, ty, tz, height=7)

    w.build(col, cube, mats)
    add_hanging_lantern(col, (lx + 0.5, ly - 2.6, lz + 2.8), energy=280.0)
    add_hanging_lantern(col, (lx - 1.8, ly - 2.6, lz + 2.5), energy=240.0)

    add_light(col, "AlpineSun", "SUN", (0, 0, 22), (1.0, 0.85, 0.65), energy=3.4, rot_deg=(70, 0, 34), use_shadow=True)
    add_light(col, "SkyFill", "AREA", (0, 14, 20), (0.48, 0.74, 1.0), energy=480.0, radius=10.0, rot_deg=(12, 0, 0), use_shadow=False)

    # Clear elevated FP camera well ABOVE terrain (terrain at y=2 is z~10.3 -> camera at z=13.5!)
    cam = add_camera(col, loc=(0.0, 2.0, 13.5), target=(0.8, 22.0, 4.2), lens=21.0, roll_deg=-5.5)

    # Verified FP Steve right arm: skin fist forward-left, cyan shirt sleeve exiting right edge ABOVE subtitle!
    arm = build_steve_fp_arm(col, "FPSteveArm")
    arm.parent = cam
    arm.location = (0.30, -0.04, -0.78)
    arm.rotation_euler = Euler((math.radians(10.0), math.radians(-16.0), math.radians(154.0)), "XYZ")
    arm.scale = (0.64, 0.64, 0.64)

    # Tilted golden-rimmed waxed shield nose cleanly left/above the bottom-center HUD bar!
    fp_shield = build_3d_shield(col, cam, "FPWaxedShield", banner=False, waxed=True)
    fp_shield.location = (-0.42, -0.25, -1.04)
    fp_shield.rotation_euler = Euler((math.radians(-62.0), math.radians(12.0), math.radians(-16.0)), "XYZ")
    fp_shield.scale = (0.52, 0.52, 0.52)

    # Powder snow spray & glowing golden wax flecks downhill ahead of shield edge
    snow_puff = make_emissive_mat("SnowPuff", (0.94, 0.98, 1.0), strength=0.45, alpha=0.88)
    wax_gold = make_emissive_mat("WaxGold", (1.0, 0.80, 0.22), strength=2.8, alpha=0.95)
    add_particle_cubes(col, (-0.95, 5.2, 10.6), (-0.45, 1.0, -0.25), 34, snow_puff, (0.07, 0.16), 0.9, 5.2, seed=21, lift=0.55)
    add_particle_cubes(col, (0.15, 4.6, 11.1), (0.32, 1.0, -0.20), 18, wax_gold, (0.04, 0.08), 0.8, 3.6, seed=22, lift=0.38)

    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Scene 3: Mineshaft Stairway — Sparks, Translucent Wind Ring & Mob Bowling
# ---------------------------------------------------------------------------


def render_shot_03_mineshaft_sparks(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.018, 0.014, 0.014), world_strength=0.14, exposure=0.46, bloom_threshold=0.92, bloom_strength=0.36)
    col = bpy.context.scene.collection
    mats = build_common_materials()
    cube = create_unit_cube_mesh()
    w = VoxelWorld()

    for y in range(-4, 24):
        step_z = max(2, 9 - (y // 2))
        if y >= 12:
            step_z = 2  # Flat landing for Mob Bowling showcase!
        for x in range(-6, 7):
            ceil_z = step_z + 7
            if abs(x) <= 4:
                fblk = "stone" if (x + y) % 3 != 0 else "cobble"
                w.set(x, y, step_z, fblk)
                w.set(x, y, step_z - 1, "deepslate")
            if abs(x) >= 5:
                for z in range(step_z, ceil_z + 1):
                    # Visible glowing ores on camera-facing walls!
                    if (x, y, z) in {(5, 11, 4), (5, 12, 4), (5, 12, 5), (-5, 11, 5), (-5, 10, 5)}:
                        w.set(x, y, z, "diamond_ore")
                    elif (x, y, z) in {(5, 9, 6), (5, 14, 4), (-5, 14, 4)}:
                        w.set(x, y, z, "iron_ore")
                    else:
                        w.set(x, y, z, "deepslate" if z <= step_z + 3 else "stone")
            w.set(x, y, ceil_z, "deepslate_top")
            w.set(x, y, ceil_z + 1, "deepslate")

        if y % 5 == 0 and y >= 0:
            for z in range(step_z + 1, step_z + 7):
                w.set(-4, y, z, "oak_log")
                w.set(4, y, z, "oak_log")
            for x in range(-4, 5):
                w.set(x, y, step_z + 6, "oak_planks")

    for x in range(-6, 7):
        for z in range(1, 12):
            w.set(x, 24, z, "deepslate")

    w.build(col, cube, mats)

    for tx, ty, tz in [(-3.6, 5.5, 9.2), (3.6, 5.5, 9.2), (-3.6, 10.5, 6.2), (3.6, 10.5, 6.2), (-3.6, 15.5, 4.6), (3.6, 15.5, 4.6)]:
        add_wall_torch(col, (tx, ty, tz), rot_deg=(0, 18 if tx < 0 else -18, 0))

    add_cave_mist(col, (0.0, 10.0, 5.2), (12.0, 26.0, 11.0), (0.95, 0.56, 0.28), density=0.007)

    add_light(col, "ShaftKey", "AREA", (-1.8, 16.5, 8.2), (1.0, 0.80, 0.56), energy=320.0, radius=3.5, rot_deg=(-46, 0, -24), use_shadow=True)
    add_light(col, "SparkLight", "POINT", (0.1, 11.0, 3.6), (1.0, 0.54, 0.12), energy=260.0, radius=1.2, use_shadow=False)
    add_light(col, "RimCyan", "POINT", (3.2, 15.5, 5.4), (0.38, 0.86, 1.0), energy=150.0, radius=1.5, use_shadow=False)

    # Steve mid-360° Spin-Boost solidly grounded on the flat stone landing (step_z=2 -> top=3.0!)
    build_steve_surfer(col, loc=(-0.55, 13.0, 3.04), yaw_deg=14.0, slope_pitch_deg=3.0, carve_roll_deg=11.0, spin_deg=36.0, banner=True, waxed=False)

    # Wide, soft translucent cyan wind-ribbon ring around Steve
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=10, major_radius=1.55, minor_radius=0.055, location=(-0.55, 13.0, 3.88))
    ring = bpy.context.active_object
    ring.name = "SpinWindRing"
    ring.scale = (1.0, 1.0, 0.42)
    ring.rotation_euler = Euler((math.radians(10.0), math.radians(-8.0), 0.0), "XYZ")
    ring.data.materials.append(make_emissive_mat("WindRingMat", (0.36, 0.90, 1.0), strength=1.9, alpha=0.28, roughness=0.2))

    # Full tumbling Skeleton clearly centered-right on the open landing (ZERO clipping or border cropping!)
    build_skeleton_tumbling(col, loc=(1.55, 14.3, 3.72), rot_deg=(-26.0, 44.0, -35.0))

    # Blazing, unmistakable orange-gold spark shower erupting from the shield-stone contact edge!
    spark_hot = make_emissive_mat("SparkHot", (1.0, 0.92, 0.32), strength=6.6)
    spark_org = make_emissive_mat("SparkOrg", (1.0, 0.44, 0.06), strength=4.8)
    add_particle_cubes(col, (-0.55, 12.6, 3.16), (-0.42, -1.0, 0.30), 48, spark_hot, (0.055, 0.11), 0.85, 4.6, seed=31, lift=1.05, streak=True)
    add_particle_cubes(col, (-0.65, 13.3, 3.18), (-0.85, -0.35, 0.34), 38, spark_org, (0.060, 0.12), 0.95, 4.4, seed=32, lift=1.10, streak=True)
    add_particle_cubes(col, (-0.25, 12.3, 3.15), (0.38, -1.0, 0.28), 32, spark_org, (0.055, 0.105), 0.80, 4.0, seed=33, lift=0.85, streak=True)

    add_camera(col, loc=(-3.25, 18.8, 5.45), target=(0.35, 13.0, 3.85), lens=25.0, roll_deg=3.0)
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Scene 4: Glacial Lake Hydroplane (Rich Blue Water, Ramp Behind, Dock Ahead!)
# ---------------------------------------------------------------------------


def render_shot_04_hydroplane(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.08, 0.22, 0.48), world_strength=0.56, exposure=0.26, bloom_threshold=1.05, bloom_strength=0.24)
    col = bpy.context.scene.collection
    mats = build_common_materials()
    cube = create_unit_cube_mesh()
    w = VoxelWorld()

    # Lakebed + rich translucent blue water (z = 0, top face = z=1.0!)
    for x in range(-18, 19):
        for y in range(-6, 36):
            w.set(x, y, -3, "cobble" if (x + y) % 3 == 0 else "dirt")
            w.set(x, y, -2, "packed_ice" if abs(x) > 11 else "dirt")
            w.set(x, y, -1, "water")
            w.set(x, y, 0, "water")

    # Blue-ice & snow launch ramp clearly visible on the RIGHT BEHIND Steve (y = 0..7, sloping down to +Y!)
    for x in range(-4, 5):
        for y in range(-2, 8):
            rz = max(0, int(round((7 - y) * 0.56)))
            blk = "blue_ice" if abs(x) <= 2 else "snow"
            for z in range(0, rz + 1):
                w.set(x, y, z, blk)

    # Glacier shoreline banks with crisp snow + calcite cliff variation
    for x in range(-18, 19):
        for y in range(-6, 36):
            if abs(x) >= 11 or y >= 26:
                h = 2 + int(max(0, (abs(x) - 11) * 0.65) + math.sin(y * 0.3 + x * 0.2) * 1.4)
                if y >= 26:
                    h = max(h, 2 + int((y - 26) * 0.7))
                for z in range(0, h + 1):
                    blk = "snow" if z == h else ("calcite" if (x + y + z) % 3 == 0 else "packed_ice")
                    w.set(x, y, z, blk)

    # Warm oak dock clearly visible on the LEFT AHEAD of Steve's travel path (y = 17..25)!
    for x in range(-3, 4):
        for y in range(17, 26):
            w.set(x, y, 1, "oak_planks")
    for px in (-3, 3):
        w.set(px, 17, 2, "oak_log")
        w.set(px, 17, 3, "oak_log")

    for tx, ty, tz in [(-12, 20, 4), (-10, 27, 5), (12, 18, 4), (11, 26, 5), (-6, 29, 6), (7, 29, 6)]:
        add_spruce_tree(w, tx, ty, tz, height=7)

    w.build(col, cube, mats)
    add_post_lantern(col, (-2.5, 17.5, 4.30), energy=115.0)
    add_post_lantern(col, (3.5, 17.5, 4.30), energy=115.0)

    add_light(col, "GlacierSun", "SUN", (0, 0, 22), (0.98, 0.96, 1.0), energy=3.4, rot_deg=(58, 0, -40), use_shadow=True)
    sky_b = add_light(col, "SkyBounce", "AREA", (0, 12, 16), (0.42, 0.76, 1.0), energy=380.0, radius=8.0, rot_deg=(16, 0, 0), use_shadow=False)
    if hasattr(sky_b.data, "specular_factor"):
        sky_b.data.specular_factor = 0.0

    # Steve skimming LEFT (+Y) toward the oak dock, facing LEFT & leaning athletically forward!
    build_steve_surfer(
        col,
        loc=(0.2, 12.2, 1.06),
        yaw_deg=0.0,
        slope_pitch_deg=-5.0,
        carve_roll_deg=6.0,
        banner=True,
        waxed=True,
        stance_yaw=34.0,
        lean_forward_deg=-14.0,
    )

    # Soft ripple contact ring on water surface right beneath shield
    bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=8, major_radius=0.92, minor_radius=0.032, location=(0.2, 12.0, 1.03))
    ripple = bpy.context.active_object
    ripple.name = "WaterRipple"
    ripple.scale = (1.0, 1.45, 0.25)
    ripple.data.materials.append(make_emissive_mat("RippleMat", (0.78, 0.96, 1.0), strength=0.75, alpha=0.52, roughness=0.1))

    # Fine cyan-white twin spray droplet plumes trailing BACK toward the blue-ice ramp (-Y RIGHT)!
    spray_white = make_emissive_mat("SprayWhite", (0.92, 0.98, 1.0), strength=0.55, alpha=0.86)
    spray_cyan = make_emissive_mat("SprayCyan", (0.30, 0.84, 1.0), strength=0.68, alpha=0.82)
    add_particle_cubes(col, (-0.28, 11.4, 1.12), (-0.52, -1.0, 0.28), 32, spray_white, (0.045, 0.115), 0.45, 3.8, seed=41, lift=0.85)
    add_particle_cubes(col, (0.68, 11.4, 1.12), (0.52, -1.0, 0.28), 32, spray_white, (0.045, 0.115), 0.45, 3.8, seed=42, lift=0.85)
    add_particle_cubes(col, (0.2, 10.6, 1.04), (0.0, -1.0, 0.05), 34, spray_cyan, (0.055, 0.125), 0.72, 4.6, seed=43, lift=0.22)

    # Wide side-quarter camera framing oak dock (LEFT), Steve (CENTER), & blue-ice ramp (RIGHT)!
    add_camera(col, loc=(-10.8, 12.2, 4.35), target=(0.8, 12.2, 1.85), lens=19.0, roll_deg=-2.0)
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    mode = parse_mode()
    RAW_SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    if mode == "shots":
        render_shot_01_deep_freeze(RAW_SHOTS_DIR / "01_deep_freeze_brittle_ice.png")
        print("Rendered 01_deep_freeze_brittle_ice.png")
        render_shot_02_frozen_peak(RAW_SHOTS_DIR / "02_frozen_peak_powder_snow.png")
        print("Rendered 02_frozen_peak_powder_snow.png")
        render_shot_03_mineshaft_sparks(RAW_SHOTS_DIR / "03_stone_mineshaft_sparks_bowling.png")
        print("Rendered 03_stone_mineshaft_sparks_bowling.png")
        render_shot_04_hydroplane(RAW_SHOTS_DIR / "04_glacial_lake_hydroplane.png")
        print("Rendered 04_glacial_lake_hydroplane.png")
    elif mode == "shots_04":
        render_shot_04_hydroplane(RAW_SHOTS_DIR / "04_glacial_lake_hydroplane.png")
        print("Rendered 04_glacial_lake_hydroplane.png")
    elif mode == "shots_fix2":
        render_shot_02_frozen_peak(RAW_SHOTS_DIR / "02_frozen_peak_powder_snow.png")
        print("Rendered 02_frozen_peak_powder_snow.png")
        render_shot_04_hydroplane(RAW_SHOTS_DIR / "04_glacial_lake_hydroplane.png")
        print("Rendered 04_glacial_lake_hydroplane.png")
    elif mode == "shots_fix":
        render_shot_02_frozen_peak(RAW_SHOTS_DIR / "02_frozen_peak_powder_snow.png")
        print("Rendered 02_frozen_peak_powder_snow.png")
        render_shot_03_mineshaft_sparks(RAW_SHOTS_DIR / "03_stone_mineshaft_sparks_bowling.png")
        print("Rendered 03_stone_mineshaft_sparks_bowling.png")
        render_shot_04_hydroplane(RAW_SHOTS_DIR / "04_glacial_lake_hydroplane.png")
        print("Rendered 04_glacial_lake_hydroplane.png")
    else:
        raise ValueError(f"Unsupported mode: {mode}")


if __name__ == "__main__":
    main()
