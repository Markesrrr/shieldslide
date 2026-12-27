#!/usr/bin/env python3
"""ShieldSlide v5 Blender 5.3.1 EEVEE Next Renderer — Polished Overhaul (mode: shots).
Upgrades:
- Fixed outward arm & leg Y-rotation signs on Steve & Skeleton (ZERO torso/limb clipping!)
- Authentic official-textured MC 26.4.1 3D torches (torch.png) & wrought-iron caged lanterns (lantern.png)
- Outdoor Sky Gradient Shader, 3D blocky Minecraft clouds, glowing square MC Sun, & towering snow-capped peaks
- Scene 01: Organic 3D-noise Deep Freeze cave (no checkerboard!), stalagmite columns, shaded cyan crystals, frosty cracks
- Scene 02: Golden-hour alpine Frozen Peak vista, pitched-roof spruce chalet with glowstone windows & chimney, refined FP waxed shield
- Scene 03: Lived-in mineshaft (rails, cobwebs, barrels, deepslate bricks), flush-mounted wall torches, un-blown-out bannered shield, bow-toting Skeleton
- Scene 04: Panoramic glacial peak backdrop, blocky clouds, detailed oak pier with pilings/railings/barrels/lanterns"""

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
ICE_GROUP = {"ice_glass", "brittle_0", "brittle_1", "brittle_2", "brittle_3"}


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
    cdata.clip_end = 350.0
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


def setup_outdoor_sky(
    horizon_col: tuple[float, float, float],
    mid_col: tuple[float, float, float],
    zenith_col: tuple[float, float, float],
    strength: float = 0.95,
    z_min: float = -0.02,
    z_max: float = 0.36,
) -> None:
    """Rich Minecraft-style vertical sky gradient shader (horizon glow -> alpine blue -> deep zenith)."""
    world = bpy.context.scene.world
    if world is None:
        return
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = z_min
    mr.inputs["From Max"].default_value = z_max
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*horizon_col, 1.0)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*zenith_col, 1.0)
    mid_el = cr.elements.new(0.32)
    mid_el.color = (*mid_col, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_mc_clouds(
    col: bpy.types.Collection,
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    z_level: float,
    seed: int = 101,
    color: tuple[float, float, float] = (0.94, 0.97, 1.0),
    emission: float = 0.45,
    alpha: float = 0.84,
    count: int = 18,
) -> None:
    """Classic flat stepped blocky 3D Minecraft clouds floating overhead (no harsh ground shadows)."""
    rng = random.Random(seed)
    mat = make_emissive_mat("MCCloudMat", color, strength=emission, alpha=alpha, roughness=0.92)
    base_mesh = create_unit_cube_mesh()
    base_mesh.materials.append(mat)
    for i in range(count):
        cx = rng.uniform(*x_range)
        cy = rng.uniform(*y_range)
        cz = z_level + rng.uniform(-0.8, 1.6)
        parts = rng.randint(2, 3)
        for p in range(parts):
            sx = rng.uniform(4.0, 9.5)
            sy = rng.uniform(3.0, 6.8)
            sz = rng.uniform(0.85, 1.25)
            ox = rng.uniform(-2.6, 2.6) if p > 0 else 0.0
            oy = rng.uniform(-2.0, 2.0) if p > 0 else 0.0
            obj = bpy.data.objects.new(f"MCCloud_{seed}_{i}_{p}", base_mesh)
            obj.location = (cx + ox, cy + oy, cz)
            obj.scale = (sx, sy, sz)
            obj.visible_shadow = False
            col.objects.link(obj)


def add_mc_sun(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    target: tuple[float, float, float] = (0.0, 12.0, 4.0),
    size: float = 5.4,
    color: tuple[float, float, float] = (1.0, 0.93, 0.72),
) -> bpy.types.Object:
    """Crisp glowing square Minecraft Sun oriented toward the scene with soft bloom halo."""
    mesh = bpy.data.meshes.new("MCSun_Mesh")
    bm = bmesh.new()
    h = size * 0.5
    v0 = bm.verts.new((-h, 0.0, -h))
    v1 = bm.verts.new((h, 0.0, -h))
    v2 = bm.verts.new((h, 0.0, h))
    v3 = bm.verts.new((-h, 0.0, h))
    bm.faces.new((v0, v1, v2, v3))
    bm.to_mesh(mesh)
    bm.free()
    mat = make_emissive_mat("MCSunMat", color, strength=3.6, alpha=1.0, roughness=0.2)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("MCSun", mesh)
    obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat("Y", "Z").to_euler()
    obj.visible_shadow = False
    col.objects.link(obj)

    # Subtle outer square halo for classic MC sun glow
    halo_mesh = mesh.copy()
    halo_mesh.name = "MCSunHalo_Mesh"
    halo_mesh.materials.clear()
    halo_mesh.materials.append(make_emissive_mat("MCSunHaloMat", color, strength=1.4, alpha=0.22, roughness=0.5))
    halo = bpy.data.objects.new("MCSunHalo", halo_mesh)
    halo.parent = obj
    halo.location = (0.0, -0.05, 0.0)
    halo.scale = (1.45, 1.0, 1.45)
    halo.visible_shadow = False
    col.objects.link(halo)
    return obj


def add_distant_mountain_range(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    cube_mesh: bpy.types.Mesh,
    peaks: list[tuple[float, float, float, float, float, float, int]],
    add_foothill_spruces: bool = True,
) -> None:
    """Build towering jagged snow-capped voxel mountain silhouettes to eliminate empty horizons.
    Each peak tuple: (cx, cy, base_z, radius_x, radius_y, peak_height, seed)."""
    mw = VoxelWorld()
    tree_spots: list[tuple[int, int, int, int]] = []
    for cx, cy, base_z, rx, ry, ph, sd in peaks:
        rng = random.Random(sd)
        x0, x1 = int(math.floor(cx - rx)), int(math.ceil(cx + rx))
        y0, y1 = int(math.floor(cy - ry)), int(math.ceil(cy + ry))
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                nx = (x - cx) / max(1.0, rx)
                ny = (y - cy) / max(1.0, ry)
                dist = math.sqrt(nx * nx + ny * ny)
                if dist >= 1.05:
                    continue
                ridge = (
                    0.18 * math.sin(x * 0.31 + sd)
                    + 0.14 * math.cos(y * 0.27 - sd * 0.7)
                    + 0.10 * math.sin((x + y) * 0.43 + sd * 0.3)
                )
                profile = max(0.0, 1.0 - dist + ridge * (1.0 - dist * 0.45))
                col_h = int(round((profile ** 1.38) * ph))
                if col_h <= 0:
                    continue
                z_top = int(round(base_z)) + col_h
                z_bot = int(round(base_z))
                # Fill only outer shell + top cap band for fast build
                z_start = max(z_bot, z_top - 6)
                for z in range(z_start, z_top + 1):
                    frac = (z - z_bot) / max(1.0, ph)
                    if z == z_top and frac >= 0.42:
                        blk = "snow"
                    elif frac >= 0.72:
                        blk = "snow" if ((x + y + z) % 4 != 0) else "calcite"
                    elif frac >= 0.40:
                        blk = "calcite" if math.sin(x * 0.4 + z * 0.5) > 0.1 else ("packed_ice" if math.cos(y * 0.35 - z * 0.3) > 0.2 else "stone")
                    else:
                        blk = "deepslate" if z < z_bot + 3 else "stone"
                    mw.set(x, y, z, blk)
                if add_foothill_spruces and 0.14 <= (col_h / max(1.0, ph)) <= 0.36 and rng.random() < 0.032:
                    tree_spots.append((x, y, z_top, rng.randint(5, 8)))

    for tx, ty, tz, th in tree_spots[:24]:
        add_spruce_tree(mw, tx, ty, tz, height=th)
    mw.build(col, cube_mesh, mats)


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
    bsdf.inputs["Roughness"].default_value = 0.72
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TEX_DIR / f"destroy_stage_{stage}.png"), check_existing=True)
    tex.interpolation = "Closest"

    tint_mix = nt.nodes.new("ShaderNodeMix")
    tint_mix.data_type = "RGBA"
    tint_mix.blend_type = "MULTIPLY"
    tint_mix.inputs["Factor"].default_value = 1.0
    tint_mix.inputs["B"].default_value = (0.10, 0.28, 0.48, 1.0)
    nt.links.new(tex.outputs["Color"], tint_mix.inputs["A"])
    nt.links.new(tint_mix.outputs["Result"], bsdf.inputs["Base Color"])

    alpha_mul = nt.nodes.new("ShaderNodeMath")
    alpha_mul.operation = "MULTIPLY"
    alpha_mul.inputs[1].default_value = 0.72
    nt.links.new(tex.outputs["Alpha"], alpha_mul.inputs[0])
    nt.links.new(alpha_mul.outputs["Value"], bsdf.inputs["Alpha"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_cutout_material(name: str, tex_name: str, roughness: float = 0.75, spec: float = 0.35) -> bpy.types.Material:
    """Alpha-cutout Minecraft block/prop material (rails, cobwebs) with crisp pixel edges."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    set_blend_mode(mat, True)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TEX_DIR / f"{tex_name}.png"), check_existing=True)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_mask_material(
    name: str,
    tex_name: str,
    glow_color: tuple[float, float, float],
    lo_thresh: float = 0.55,
    hi_thresh: float = 0.78,
    emission_strength: float = 3.0,
    roughness: float = 0.65,
) -> bpy.types.Material:
    """Official MC texture where dark wood/iron stays matte and only bright flame/glass pixels glow!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    set_blend_mode(mat, False)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(TEX_DIR / f"{tex_name}.png"), check_existing=True)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    bw = nt.nodes.new("ShaderNodeRGBToBW")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = lo_thresh
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = hi_thresh
    ramp.color_ramp.elements[1].color = (*glow_color, 1.0)
    nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
    nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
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
        "spruce_planks": make_block_material("mat_spruce_planks", "spruce_planks", roughness=0.84),
        "oak_log": make_block_material("mat_oak_log", "oak_log", roughness=0.88),
        "spruce_log": make_block_material("mat_spruce_log", "spruce_log", roughness=0.88),
        "spruce_leaves": make_block_material("mat_spruce_leaves", "spruce_leaves", roughness=0.84, tint=(0.40, 0.64, 0.52)),
        "deepslate_bricks": make_block_material("mat_deepslate_bricks", "deepslate_bricks", roughness=0.90),
        "barrel_side": make_block_material("mat_barrel_side", "barrel_side", roughness=0.84),
        "barrel_top": make_block_material("mat_barrel_top", "barrel_top", roughness=0.84),
        "glowstone": make_block_material("mat_glowstone", "glowstone", roughness=0.40, emission_strength=2.2, emission_color=(1.0, 0.72, 0.30), ao_factor=0.0),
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

    def set(self, x: int, y: int, z: int, key: str | None) -> None:
        if key is None:
            self.blocks.pop((x, y, z), None)
        else:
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
        trans_faces: dict[str, list[tuple[tuple[int, int, int], tuple[int, int, int]]]] = {}
        for (x, y, z), key in self.blocks.items():
            if key in TRANSPARENT_KEYS:
                for d in neighbors:
                    nk = self.blocks.get((x + d[0], y + d[1], z + d[2]))
                    if nk is None or (nk in TRANSPARENT_KEYS and nk != key and not (key in ICE_GROUP and nk in ICE_GROUP)):
                        trans_faces.setdefault(key, []).append(((x, y, z), d))
                continue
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

        # Build face-culled combined meshes for transparent blocks (ZERO internal vertical stripes!)
        quad_defs = {
            (1, 0, 0):  ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
            (-1, 0, 0): ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
            (0, 1, 0):  ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),
            (0, -1, 0): ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
            (0, 0, 1):  ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
            (0, 0, -1): ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)),
        }
        for key, face_list in trans_faces.items():
            mesh = bpy.data.meshes.new(f"TransMesh_{key}")
            bm = bmesh.new()
            uv_layer = bm.loops.layers.uv.new("UVMap")
            for (x, y, z), d in face_list:
                vs = [bm.verts.new((x + cx, y + cy, z + cz)) for (cx, cy, cz) in quad_defs[d]]
                f = bm.faces.new(vs)
                for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    loop[uv_layer].uv = uv
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(mats[key])
            obj = bpy.data.objects.new(f"Trans_{key}", mesh)
            if key == "water":
                obj.visible_shadow = False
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
    wood_mat = make_block_material(name + "_Wood", "oak_planks", roughness=0.78, ao_factor=0.16)
    iron_mat = make_emissive_mat(name + "_IronRim", (0.34, 0.40, 0.48), strength=0.04, roughness=0.38)
    rim_mat = (
        make_emissive_mat(name + "_GoldRim", (0.92, 0.64, 0.14), strength=0.36, roughness=0.28)
        if waxed
        else iron_mat
    )
    rivet_mat = make_emissive_mat(name + "_Rivet", (0.22, 0.27, 0.34), strength=0.02, roughness=0.34)
    face_mat = (
        make_block_material(name + "_BannerFace", "shield_banner_glacier", roughness=0.46, coat=0.18, emission_strength=0.12, ao_factor=0.08)
        if banner
        else make_block_material(name + "_PlainFace", "oak_planks", roughness=0.72, ao_factor=0.14)
    )

    board = bpy.data.objects.new(name + "_Board", create_unit_cube_mesh())
    board.scale = (w, l, h)
    board.location = (0.0, 0.0, h * 0.5)
    board.data.materials.append(wood_mat)
    board.parent = pivot
    col.objects.link(board)

    if banner:
        plate = bpy.data.objects.new(name + "_BannerPlate", create_unit_cube_mesh())
        plate.scale = (w * 0.90, l * 0.92, 0.024)
        plate.location = (0.0, 0.0, h + 0.008)
        plate.data.materials.append(face_mat)
        plate.parent = pivot
        col.objects.link(plate)

    rim_t = 0.075
    for sx, sy, px, py in (
        (w + rim_t, rim_t, 0.0, l * 0.5),
        (w + rim_t, rim_t, 0.0, -l * 0.5),
        (rim_t, l + rim_t, w * 0.5, 0.0),
        (rim_t, l + rim_t, -w * 0.5, 0.0),
    ):
        bar = bpy.data.objects.new(f"{name}_Rim", create_unit_cube_mesh())
        bar.scale = (sx, sy, h + 0.036)
        bar.location = (px, py, h * 0.5 + 0.010)
        bar.data.materials.append(rim_mat)
        bar.parent = pivot
        col.objects.link(bar)

    # Dark iron corner rivets for authentic medieval Minecraft shield craftsmanship
    for rx in (-w * 0.5, w * 0.5):
        for ry in (-l * 0.5, l * 0.5):
            riv = bpy.data.objects.new(f"{name}_Rivet", create_unit_cube_mesh())
            riv.scale = (0.06, 0.06, h + 0.052)
            riv.location = (rx, ry, h * 0.5 + 0.014)
            riv.data.materials.append(rivet_mat)
            riv.parent = pivot
            col.objects.link(riv)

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
    stance_yaw: float = 62.0,
    lean_forward_deg: float = 8.0,
    head_yaw_extra: float = 0.0,
) -> bpy.types.Object:
    """Anatomically joint-pivoted Minecraft Steve standing solidly ON his surfing shield.
    Verified Blender right-hand rule: +Y rot swings -Z arm OUTWARD to -X; -Y rot swings -Z arm OUTWARD to +X!"""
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

    # Pelvis joint positioned so wide-stance boots plant solidly ON TOP of the shield (z=0.115)!
    pelvis = bpy.data.objects.new("StevePelvis", None)
    pelvis.location = (0.0, 0.0, 0.115 + 11.4 * s)
    pelvis.rotation_euler = Euler((0.0, 0.0, math.radians(stance_yaw + spin_deg * 0.55)), "XYZ")
    pelvis.parent = root
    col.objects.link(pelvis)

    # Wide snowboarder stance along Steve's local +/-X (aligned with shield length +/-Y when stance_yaw ~ +-62 deg)
    leg_r = make_uv_box(
        "LegR", (4 * s, 4 * s, 12 * s), skin,
        {"front": (4, 20, 8, 32), "back": (12, 20, 16, 32), "right": (0, 20, 4, 32), "left": (8, 20, 12, 32), "top": (4, 16, 8, 20), "bottom": (8, 16, 12, 20)},
        pivot_offset=(0.0, 0.0, -6 * s),
    )
    leg_r.location = (-2.1 * s, 0.0, 0.0)
    leg_r.rotation_euler = Euler((math.radians(6.0), math.radians(18.0), 0.0), "XYZ")
    leg_r.parent = pelvis
    col.objects.link(leg_r)

    leg_l = make_uv_box(
        "LegL", (4 * s, 4 * s, 12 * s), skin,
        {"front": (20, 52, 24, 64), "back": (28, 52, 32, 64), "right": (16, 52, 20, 64), "left": (24, 52, 28, 64), "top": (20, 48, 24, 52), "bottom": (24, 48, 28, 52)},
        pivot_offset=(0.0, 0.0, -6 * s),
    )
    leg_l.location = (2.1 * s, 0.0, 0.0)
    leg_l.rotation_euler = Euler((math.radians(-6.0), math.radians(-18.0), 0.0), "XYZ")
    leg_l.parent = pelvis
    col.objects.link(leg_l)

    # Torso rises UPWARD from pelvis joint (pivot_offset = (0, 0, +6*s))
    torso = make_uv_box(
        "Torso", (8 * s, 4 * s, 12 * s), skin,
        {"front": (20, 20, 28, 32), "back": (32, 20, 40, 32), "right": (16, 20, 20, 32), "left": (28, 20, 32, 32), "top": (20, 16, 28, 20), "bottom": (28, 16, 36, 20)},
        pivot_offset=(0.0, 0.0, 6 * s),
    )
    torso.location = (0.0, 0.0, -0.35 * s)
    torso.rotation_euler = Euler((math.radians(lean_forward_deg), math.radians(carve_roll_deg * 0.30), 0.0), "XYZ")
    torso.parent = pelvis
    col.objects.link(torso)

    # Head sits directly atop torso neck joint looking dynamically forward along surf path!
    head = make_uv_box(
        "Head", (8 * s, 8 * s, 8 * s), skin,
        {"front": (8, 8, 16, 16), "back": (24, 8, 32, 16), "right": (0, 8, 8, 16), "left": (16, 8, 24, 16), "top": (8, 0, 16, 8), "bottom": (16, 0, 24, 8)},
        pivot_offset=(0.0, 0.0, 4 * s),
    )
    head.location = (0.0, 0.0, 11.7 * s)
    head.rotation_euler = Euler((math.radians(-6.0), 0.0, math.radians(-stance_yaw * 0.85 - spin_deg * 0.35 + head_yaw_extra)), "XYZ")
    head.parent = torso
    col.objects.link(head)

    # FIXED OUTWARD ARMS:
    # R_y(+54 deg) * (0,0,-1) = (-sin 54, 0, -cos 54) -> cleanly OUTWARD to -X!
    # R_y(-58 deg) * (0,0,-1) = (+sin 58, 0, -cos 58) -> cleanly OUTWARD to +X!
    arm_r = make_uv_box(
        "ArmR", (4 * s, 4 * s, 12 * s), skin,
        {"front": (44, 20, 48, 32), "back": (52, 20, 56, 32), "right": (40, 20, 44, 32), "left": (48, 20, 52, 32), "top": (44, 16, 48, 20), "bottom": (48, 16, 52, 20)},
        pivot_offset=(0.0, 0.0, -5.2 * s),
    )
    arm_r.location = (-6.0 * s, 0.0, 10.6 * s)
    arm_r.rotation_euler = Euler((math.radians(18.0), math.radians(54.0), math.radians(-8.0)), "XYZ")
    arm_r.parent = torso
    col.objects.link(arm_r)

    arm_l = make_uv_box(
        "ArmL", (4 * s, 4 * s, 12 * s), skin,
        {"front": (36, 52, 40, 64), "back": (44, 52, 48, 64), "right": (32, 52, 36, 64), "left": (40, 52, 44, 64), "top": (36, 48, 40, 52), "bottom": (40, 48, 44, 52)},
        pivot_offset=(0.0, 0.0, -5.2 * s),
    )
    arm_l.location = (6.0 * s, 0.0, 10.6 * s)
    arm_l.rotation_euler = Euler((math.radians(-18.0), math.radians(-58.0), math.radians(8.0)), "XYZ")
    arm_l.parent = torso
    col.objects.link(arm_l)

    return root


def add_mc_bow_prop(col: bpy.types.Collection, parent: bpy.types.Object, loc: tuple[float, float, float]) -> None:
    """Clear dark-oak Minecraft bow prop held clearly AWAY from the tumbling Skeleton's skull."""
    wood_mat = make_emissive_mat("BowWoodMat", (0.36, 0.22, 0.10), strength=0.06, roughness=0.78)
    str_mat = make_emissive_mat("BowStringMat", (0.90, 0.92, 0.94), strength=0.14, roughness=0.55)
    bow = bpy.data.objects.new("SkelBow", None)
    bow.parent = parent
    bow.location = Vector(loc)
    bow.rotation_euler = Euler((math.radians(8.0), math.radians(-18.0), math.radians(15.0)), "XYZ")
    col.objects.link(bow)
    for sx, sy, sz, px, py, pz, ry in (
        (0.085, 0.085, 0.44, 0.0, 0.0, 0.0, 0.0),
        (0.08, 0.08, 0.36, 0.09, 0.0, 0.32, -32.0),
        (0.08, 0.08, 0.36, 0.09, 0.0, -0.32, 32.0),
    ):
        seg = bpy.data.objects.new("BowSeg", create_unit_cube_mesh())
        seg.scale = (sx, sy, sz)
        seg.location = (px, py, pz)
        seg.rotation_euler = Euler((0.0, math.radians(ry), 0.0), "XYZ")
        seg.data.materials.append(wood_mat)
        seg.parent = bow
        col.objects.link(seg)
    bstr = bpy.data.objects.new("BowString", create_unit_cube_mesh())
    bstr.scale = (0.025, 0.025, 0.90)
    bstr.location = (0.18, 0.0, 0.0)
    bstr.data.materials.append(str_mat)
    bstr.parent = bow
    col.objects.link(bstr)


def build_skeleton_tumbling(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
) -> bpy.types.Object:
    """Anatomically connected tumbling Minecraft Skeleton with splayed outward limbs & bow."""
    root = bpy.data.objects.new("SkeletonBowl", None)
    root.location = Vector(loc)
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(root)

    mat = make_skin_mat("SkeletonMat", "skeleton.png", emission_boost=0.28)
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

    for nm, lx, rx, ry in (("SkelLegL", 2.1 * s, 28.0, -20.0), ("SkelLegR", -2.1 * s, -34.0, 24.0)):
        leg = make_uv_box(
            nm, (2 * s, 2 * s, 12 * s), mat,
            {"front": (2, 18, 4, 30), "back": (6, 18, 8, 30), "right": (0, 18, 2, 30), "left": (4, 18, 6, 30), "top": (2, 16, 4, 18), "bottom": (4, 16, 6, 18)},
            tw, th, pivot_offset=(0.0, 0.0, -6 * s),
        )
        leg.location = (lx, 0.0, 0.2 * s)
        leg.rotation_euler = Euler((math.radians(rx), math.radians(ry), 0.0), "XYZ")
        leg.parent = torso
        col.objects.link(leg)

    # FIXED OUTWARD SPLAY: arms opened cleanly away from skull & torso for unmistakable bow silhouette!
    arm_r_ref = None
    for nm, lx, rx, ry in (("SkelArmL", 5.0 * s, -32.0, -76.0), ("SkelArmR", -5.0 * s, 44.0, 68.0)):
        arm = make_uv_box(
            nm, (2 * s, 2 * s, 12 * s), mat,
            {"front": (42, 18, 44, 30), "back": (46, 18, 48, 30), "right": (40, 18, 42, 30), "left": (44, 18, 46, 30), "top": (42, 16, 44, 18), "bottom": (44, 16, 46, 18)},
            tw, th, pivot_offset=(0.0, 0.0, -5 * s),
        )
        arm.location = (lx, 0.0, 10.6 * s)
        arm.rotation_euler = Euler((math.radians(rx), math.radians(ry), 0.0), "XYZ")
        arm.parent = torso
        col.objects.link(arm)
        if nm == "SkelArmR":
            arm_r_ref = arm
    if arm_r_ref is not None:
        add_mc_bow_prop(col, arm_r_ref, (-0.12, 0.14, -11.5 * s))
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
    """Shaded flat-faceted translucent glacial-cyan Deep Freeze crystal cluster (NO blown-out white cones!)."""
    rng = random.Random(seed)
    mat = bpy.data.materials.get("CrystalShardMat")
    if mat is None:
        mat = bpy.data.materials.new("CrystalShardMat")
        mat.use_nodes = True
        set_blend_mode(mat, True)
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.12, 0.68, 1.0, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.08
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.05
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.85
        bsdf.inputs["Emission Color"].default_value = (0.10, 0.60, 1.0, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.72
        bsdf.inputs["Alpha"].default_value = 0.88
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    core_mat = bpy.data.materials.get("CrystalCoreMat")
    if core_mat is None:
        core_mat = bpy.data.materials.new("CrystalCoreMat")
        core_mat.use_nodes = True
        set_blend_mode(core_mat, False)
        bsdf = next(n for n in core_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.05, 0.36, 0.82, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.14
        bsdf.inputs["Emission Color"].default_value = (0.06, 0.42, 0.88, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.48

    for i in range(5):
        h = (0.75 + rng.random() * 1.15) * scale
        r1 = (0.16 + rng.random() * 0.10) * scale
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r1, radius2=0.025 * scale, depth=h, location=loc)
        shard = bpy.context.active_object
        shard.name = f"IceShard_{seed}_{i}"
        for poly in shard.data.polygons:
            poly.use_smooth = False
        ang_x = math.radians(rng.uniform(-34, 34))
        ang_y = math.radians(rng.uniform(-34, 34))
        if i == 0:
            ang_x, ang_y = math.radians(rng.uniform(-8, 8)), math.radians(rng.uniform(-8, 8))
        shard.rotation_euler = Euler((ang_x, ang_y, math.radians(rng.uniform(0, 180))), "XYZ")
        shard.location = Vector(loc) + Vector((rng.uniform(-0.26, 0.26) * scale, rng.uniform(-0.26, 0.26) * scale, h * 0.32))
        shard.data.materials.append(core_mat if i == 0 else mat)


def add_cutout_quad(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float],
    rot_deg: tuple[float, float, float],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    """Single UV-mapped cutout quad (for iron rail tracks & hanging mineshaft cobwebs)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    hx, hy = size[0] * 0.5, size[1] * 0.5
    v0 = bm.verts.new((-hx, -hy, 0.0))
    v1 = bm.verts.new((hx, -hy, 0.0))
    v2 = bm.verts.new((hx, hy, 0.0))
    v3 = bm.verts.new((-hx, hy, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, coords in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = coords
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def add_barrel_prop(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    mats: dict[str, bpy.types.Material],
    rot_z_deg: float = 0.0,
) -> bpy.types.Object:
    """Authentic MC oak barrel with barrel_side on flanks and barrel_top on ends."""
    mesh = bpy.data.meshes.new("Barrel_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        f.material_index = 1 if abs(n.z) > 0.5 else 0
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
    mesh.materials.append(mats["barrel_side"])
    mesh.materials.append(mats["barrel_top"])
    obj = bpy.data.objects.new("Barrel", mesh)
    obj.location = (loc[0] + 0.5, loc[1] + 0.5, loc[2] + 0.5)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    col.objects.link(obj)
    return obj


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


def add_wall_torch(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    energy: float = 85.0,
) -> None:
    """Authentic official-textured MC 26.4.1 torch.png 2x2x10px torch with glowing ember head & flame."""
    torch_mat = bpy.data.materials.get("TorchTexMat")
    if torch_mat is None:
        torch_mat = make_emissive_mask_material(
            "TorchTexMat", "torch", (1.0, 0.56, 0.12),
            lo_thresh=0.60, hi_thresh=0.78, emission_strength=2.1, roughness=0.72,
        )
    flame_mat = bpy.data.materials.get("TorchFlameWispMat")
    if flame_mat is None:
        flame_mat = make_emissive_mat("TorchFlameWispMat", (1.0, 0.48, 0.06), strength=2.0, alpha=0.86, roughness=0.3)
    smoke_mat = bpy.data.materials.get("TorchSmokeMat")
    if smoke_mat is None:
        smoke_mat = make_emissive_mat("TorchSmokeMat", (0.22, 0.22, 0.24), strength=0.02, alpha=0.55, roughness=0.95)

    p = bpy.data.objects.new("TorchPivot", None)
    p.location = Vector(loc)
    rot_e = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    p.rotation_euler = rot_e
    col.objects.link(p)

    stick = make_uv_box(
        "TorchStick", (0.125, 0.125, 0.625), torch_mat,
        {
            "front": (7, 6, 9, 16),
            "back": (7, 6, 9, 16),
            "left": (7, 6, 9, 16),
            "right": (7, 6, 9, 16),
            "top": (7, 6, 9, 8),
            "bottom": (7, 14, 9, 16),
        },
        tex_w=16.0, tex_h=16.0, pivot_offset=(0.0, 0.0, 0.3125),
    )
    stick.parent = p
    col.objects.link(stick)

    flame = bpy.data.objects.new("TorchFlame", create_unit_cube_mesh())
    flame.scale = (0.085, 0.085, 0.11)
    flame.location = (0.0, 0.0, 0.66)
    flame.rotation_euler = Euler((0.0, 0.0, math.radians(45.0)), "XYZ")
    flame.data.materials.append(flame_mat)
    flame.visible_shadow = False
    flame.parent = p
    col.objects.link(flame)

    smoke = bpy.data.objects.new("TorchSmoke", create_unit_cube_mesh())
    smoke.scale = (0.055, 0.055, 0.055)
    smoke.location = (0.0, 0.0, 0.80)
    smoke.data.materials.append(smoke_mat)
    smoke.visible_shadow = False
    smoke.parent = p
    col.objects.link(smoke)

    tip_world = Vector(loc) + (rot_e.to_matrix() @ Vector((0.0, 0.0, 0.72)))
    out_push = rot_e.to_matrix() @ Vector((0.0, 0.0, 0.14))
    lo = add_light(
        col, "TorchLight", "POINT",
        (tip_world.x + out_push.x, tip_world.y + out_push.y, tip_world.z + out_push.z),
        (1.0, 0.60, 0.20), energy=energy, radius=0.45, use_shadow=False,
    )
    if hasattr(lo.data, "specular_factor"):
        lo.data.specular_factor = 0.20


def _get_lantern_materials(tint: tuple[float, float, float]) -> tuple[bpy.types.Material, bpy.types.Material]:
    mat_key = f"LanternTexMat_{int(tint[0]*100)}_{int(tint[1]*100)}_{int(tint[2]*100)}"
    lmat = bpy.data.materials.get(mat_key)
    if lmat is None:
        lmat = make_emissive_mask_material(
            mat_key, "lantern", tint,
            lo_thresh=0.42, hi_thresh=0.62, emission_strength=2.8, roughness=0.55,
        )
    iron_mat = bpy.data.materials.get("LanternIronMat")
    if iron_mat is None:
        iron_mat = make_emissive_mat("LanternIronMat", (0.14, 0.16, 0.19), strength=0.02, roughness=0.52)
    return lmat, iron_mat


def _build_mc_lantern(
    col: bpy.types.Collection,
    name: str,
    body_center: tuple[float, float, float],
    tint: tuple[float, float, float],
) -> bpy.types.Object:
    """Official MC 26.4.1 lantern.png 6x6x7px iron-caged glowing lantern + 4x4x2 collar + top ring."""
    lmat, iron_mat = _get_lantern_materials(tint)
    root = bpy.data.objects.new(name, None)
    root.location = Vector(body_center)
    col.objects.link(root)

    body = make_uv_box(
        f"{name}_Body", (0.375, 0.375, 0.4375), lmat,
        {
            "front": (0, 2, 6, 9),
            "back": (0, 2, 6, 9),
            "left": (0, 2, 6, 9),
            "right": (0, 2, 6, 9),
            "top": (0, 9, 6, 15),
            "bottom": (0, 9, 6, 15),
        },
        tex_w=16.0, tex_h=16.0,
    )
    body.parent = root
    col.objects.link(body)

    collar = make_uv_box(
        f"{name}_Collar", (0.25, 0.25, 0.125), lmat,
        {
            "front": (1, 0, 5, 2),
            "back": (1, 0, 5, 2),
            "left": (1, 0, 5, 2),
            "right": (1, 0, 5, 2),
            "top": (1, 9, 5, 13),
            "bottom": (1, 9, 5, 13),
        },
        tex_w=16.0, tex_h=16.0,
    )
    collar.location = (0.0, 0.0, 0.281)
    collar.parent = root
    col.objects.link(collar)

    ring = bpy.data.objects.new(f"{name}_Loop", create_unit_cube_mesh())
    ring.scale = (0.14, 0.04, 0.10)
    ring.location = (0.0, 0.0, 0.39)
    ring.data.materials.append(iron_mat)
    ring.parent = root
    col.objects.link(ring)
    return root


def add_hanging_lantern(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    ceiling_z: float | None = None,
    tint: tuple[float, float, float] = (1.0, 0.66, 0.24),
    energy: float = 125.0,
) -> None:
    """Official lantern.png hanging lantern with linked alternating iron chain reaching ceiling_z."""
    x, y, z = loc
    _build_mc_lantern(col, "HangingLantern", (x, y, z), tint)
    _, iron_mat = _get_lantern_materials(tint)
    top_z = ceiling_z if ceiling_z is not None else z + 2.2
    cz = z + 0.48
    idx = 0
    while cz < top_z:
        link = bpy.data.objects.new(f"ChainLink_{idx}", create_unit_cube_mesh())
        link.scale = (0.06, 0.03, 0.16)
        link.location = (x, y, min(cz, top_z))
        link.rotation_euler = Euler((0.0, 0.0, math.radians(90.0 if idx % 2 else 0.0)), "XYZ")
        link.data.materials.append(iron_mat)
        col.objects.link(link)
        cz += 0.14
        idx += 1
    lo = add_light(col, "LanternGlow", "POINT", (x, y, z - 0.08), tint, energy=energy, radius=0.45, use_shadow=False)
    if hasattr(lo.data, "specular_factor"):
        lo.data.specular_factor = 0.28


def add_post_lantern(
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    tint: tuple[float, float, float] = (1.0, 0.66, 0.24),
    energy: float = 110.0,
) -> None:
    """Official lantern.png lantern resting flush ON TOP of a wooden post (loc = bottom-center base)."""
    x, y, z_base = loc
    body_z = z_base + 0.21875
    _build_mc_lantern(col, "PostLantern", (x, y, body_z), tint)
    lo = add_light(col, "PostLanternGlow", "POINT", (x, y, body_z + 0.06), tint, energy=energy, radius=0.28, use_shadow=False)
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
    """Clean layered Minecraft spruce tree WITHOUT chunky full snow cubes stuck in side leaves."""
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
    # Crisp thin snow cap added onto leaf tops in post pass via add_spruce_snow_caps()


def add_spruce_snow_caps(col: bpy.types.Collection, world: VoxelWorld, mats: dict[str, bpy.types.Material]) -> None:
    """Place authentic thin 0.16-block Minecraft snow layers flush atop exposed spruce leaves."""
    snow_mesh = create_unit_cube_mesh()
    snow_mesh.materials.append(mats["snow"])
    for (x, y, z), key in world.blocks.items():
        if key != "spruce_leaves":
            continue
        if (x, y, z + 1) in world.blocks:
            continue
        if (x + y + z) % 3 == 0:
            continue
        cap = bpy.data.objects.new(f"SnowCap_{x}_{y}_{z}", snow_mesh)
        cap.location = (x + 0.5, y + 0.5, z + 1.08)
        cap.scale = (1.0, 1.0, 0.16)
        col.objects.link(cap)


# ---------------------------------------------------------------------------
# Scene 1: 26.4 Deep Freeze Ice Cave — Cracked Brittle Ice Bridge
# ---------------------------------------------------------------------------


def _cave_wall_block(x: int, y: int, z: int) -> str:
    """Organic 3D geological noise veins (ZERO unnatural checkerboard patterns!)."""
    n = (
        math.sin(x * 0.32 + y * 0.24) * math.cos(z * 0.38 - y * 0.18)
        + 0.5 * math.sin((x - z) * 0.22 + y * 0.11)
    )
    if n > 0.45:
        return "calcite"
    if n < -0.35 or z < 1:
        return "blue_ice"
    return "packed_ice"


def render_shot_01_deep_freeze(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.015, 0.048, 0.105), world_strength=0.22, exposure=0.40, bloom_threshold=1.0, bloom_strength=0.26)
    col = bpy.context.scene.collection
    mats = build_common_materials()
    cube = create_unit_cube_mesh()
    w = VoxelWorld()

    # Deep organic Ice Cavern extending far into glowing cyan mist (y = -12..26)
    for x in range(-12, 13):
        for y in range(-12, 27):
            arch_h = 11 - int(abs(x) * 0.38) + int(math.sin(y * 0.28 + x * 0.20) * 0.9)
            w.set(x, y, -5, "blue_ice" if math.sin(x * 0.3 + y * 0.2) < 0.1 else "packed_ice")
            wall_x = 9 + int(math.sin(y * 0.28) * 1.1)
            if abs(x) >= wall_x:
                for z in range(-4, arch_h + 1):
                    w.set(x, y, z, _cave_wall_block(x, y, z))
            w.set(x, y, arch_h, "packed_ice_bricks" if (abs(x) <= 2 and y % 4 == 0) else _cave_wall_block(x, y, arch_h))
            w.set(x, y, arch_h + 1, "deepslate")
            if 6 <= abs(x) <= 9:
                lz = 0 if x > 0 else 1
                w.set(x, y, lz, _cave_wall_block(x, y, lz))
                w.set(x, y, lz - 1, "blue_ice")

    # Distant sealed ice wall far behind the chasm gap (y = -12)
    for x in range(-12, 13):
        for z in range(-5, 13):
            w.set(x, -12, z, _cave_wall_block(x, -12, z))

    # 3 pairs of massive organic stalagmite columns + vaulted ribs + soaring chasm spires
    for cy in (-2, 6, 15):
        for sx in (-1, 1):
            px = sx * 7
            for z in range(-4, 10):
                r = 2 if z <= -1 or z >= 8 else 1
                for dx in range(-r + 1, r):
                    for dy in range(-r + 1, r):
                        if abs(dx) + abs(dy) <= r:
                            w.set(px + dx, cy + dy, z, _cave_wall_block(px + dx, cy + dy, z))
        for x in range(-9, 10):
            az = 10 - int(abs(x) * 0.34)
            w.set(x, cy, az, "packed_ice_bricks" if x % 2 == 0 else "calcite")
            w.set(x, cy, az + 1, "packed_ice")

    # Tall deep-cavern ice stalagmite spires rising dramatically from the chasm floor
    for sx, sy, top_z in [(-4, -3, 6), (4, -4, 7), (-4, 1, 5), (5, 1, 5), (3, -7, 8)]:
        for z in range(-4, top_z + 1):
            w.set(sx, sy, z, "blue_ice" if z < 1 else ("calcite" if z % 3 == 0 else "packed_ice"))
            if z < top_z - 3:
                w.set(sx + (1 if sx < 0 else -1), sy, z, "blue_ice")
                w.set(sx, sy + 1, z, "packed_ice")

    # Sweeping Brittle Ice bridge: shattered chasm gap BEHIND Steve (y = 2..5), intact ahead (y = 10..18)!
    shattered = {(0, 2), (1, 2), (-1, 2), (0, 3), (1, 3), (0, 4), (-1, 4), (0, 5)}
    cracked_overlays = []
    for y in range(-6, 20):
        cx = int(round(math.sin(y * 0.14) * 1.0))
        for dx in range(-2, 3):
            bx = cx + dx
            if (bx, y) in shattered:
                continue
            if 0 <= y <= 8:
                blk = "brittle_3" if abs(dx) <= 1 and y <= 6 else "brittle_2"
                if abs(dx) <= 1:
                    stg = 8 if y <= 5 else (6 if y <= 7 else 4)
                    cracked_overlays.append((bx, y, stg))
            elif y < 0:
                blk = "brittle_2" if abs(dx) <= 1 else "packed_ice"
            else:
                blk = "brittle_0" if abs(dx) <= 1 else "ice_glass"
            w.set(bx, y, 0, blk)

    w.build(col, cube, mats)

    for bx, by, stg in cracked_overlays:
        add_crack_overlay(col, bx, by, 1.0, stg)

    # Shaded translucent glacial-cyan crystal clusters (kept cleanly inside frame edges!)
    for cx, cy, cz, sc, sd in [
        (-5.2, 4.2, 1.6, 1.15, 1),
        (5.8, 4.5, 1.0, 1.30, 2),
        (-4.6, 9.8, 1.6, 1.05, 3),
        (4.9, 9.2, 1.0, 1.10, 4),
        (4.8, -3.5, 1.0, 1.50, 5),
        (-5.2, -4.5, 2.0, 1.40, 6),
    ]:
        add_crystal_cluster(col, (cx, cy, cz), scale=sc, seed=sd)

    rng = random.Random(2641)
    for _ in range(30):
        ix = rng.randint(-8, 8)
        iy = rng.randint(-8, 18)
        top_z = 11 - int(abs(ix) * 0.38) - 0.05
        add_icicle(col, ix + 0.5, iy + 0.5, top_z, rng.randint(2, 4), mats)

    # Authentic wrought-iron lantern.png hanging lanterns anchored solidly into vaulted ceiling!
    add_hanging_lantern(col, (-4.5, 6.5, 5.8), ceiling_z=10.0, energy=120.0)
    add_hanging_lantern(col, (4.5, -1.5, 6.0), ceiling_z=10.0, energy=125.0)
    add_hanging_lantern(col, (4.8, 13.5, 6.0), ceiling_z=9.8, energy=105.0)
    add_cave_mist(col, (0.0, 4.0, 3.8), (22.0, 38.0, 15.0), (0.28, 0.72, 1.0), density=0.0085)

    # ZERO specular orb discs on glossy ice from wide soft chasm fill lights!
    cg1 = add_light(col, "ChasmGlow1", "POINT", (0.0, 3.5, -2.5), (0.22, 0.84, 1.0), energy=260.0, radius=3.0, use_shadow=False)
    cg2 = add_light(col, "ChasmGlow2", "POINT", (0.0, -5.5, -2.2), (0.20, 0.78, 1.0), energy=210.0, radius=3.2, use_shadow=False)
    for lg in (cg1, cg2):
        if hasattr(lg.data, "specular_factor"):
            lg.data.specular_factor = 0.0
    key_ice = add_light(col, "KeyIce", "AREA", (-4.8, 12.6, 8.2), (0.84, 0.94, 1.0), energy=420.0, radius=0.65, rot_deg=(46, 0, -24), use_shadow=True)
    if hasattr(key_ice.data, "specular_factor"):
        key_ice.data.specular_factor = 0.25
    warm_rim = add_light(col, "WarmRim", "POINT", (3.6, 8.8, 2.8), (1.0, 0.74, 0.42), energy=85.0, radius=1.0, use_shadow=False)
    if hasattr(warm_rim.data, "specular_factor"):
        warm_rim.data.specular_factor = 0.0

    # Heroic front-3/4 Steve carving toward +Y (camera-left/foreground!) with clean outward arms!
    build_steve_surfer(
        col,
        loc=(0.45, 9.2, 1.05),
        yaw_deg=12.0,
        slope_pitch_deg=4.0,
        carve_roll_deg=-10.0,
        banner=True,
        waxed=False,
        stance_yaw=62.0,
        lean_forward_deg=8.0,
    )

    # Frost puffs trailing BEHIND tail edge (-Y) + tumbling blue ice chunks into chasm gap!
    frost_mat = make_emissive_mat("FrostSpray", (0.86, 0.97, 1.0), strength=0.42, alpha=0.80)
    shard_mat = make_emissive_mat("IceShard", (0.28, 0.76, 1.0), strength=0.72, alpha=0.86)
    add_particle_cubes(col, (0.55, 8.35, 1.15), (0.20, -1.0, 0.12), 28, frost_mat, (0.05, 0.13), 0.58, 3.2, seed=11, lift=0.55)
    add_particle_cubes(col, (0.25, 3.8, 0.55), (0.0, -0.35, -1.0), 20, shard_mat, (0.12, 0.25), 1.25, 2.6, seed=12, lift=-0.4)

    add_camera(col, loc=(-4.4, 15.6, 3.25), target=(0.45, 8.2, 1.85), lens=25.0, roll_deg=-3.5)
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Scene 2: Frozen Peak Powder Snow Glide (1st-Person POV + Waxed Shield)
# ---------------------------------------------------------------------------


def _build_alpine_chalet(w: VoxelWorld, cx: int, cy: int, base_z: int) -> tuple[list[tuple[float, float, float, float]], tuple[float, float, float]]:
    """Detailed pitched-roof alpine spruce chalet with glowing windows, porch eaves & chimney."""
    x0, x1 = cx - 3, cx + 3
    y0, y1 = cy - 2, cy + 3
    # Stone foundation skirt so chalet sits solidly into the alpine slope
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(base_z - 2, base_z + 1):
                w.set(x, y, z, "cobble" if (x + y) % 2 == 0 else "stone")

    # Spruce plank walls + spruce log corners + warm glowstone windows
    for z in range(base_z + 1, base_z + 4):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                on_edge = x in (x0, x1) or y in (y0, y1)
                if not on_edge:
                    continue
                is_corner = x in (x0, x1) and y in (y0, y1)
                if is_corner:
                    w.set(x, y, z, "spruce_log")
                elif z == base_z + 2 and y == y0 and x in (cx - 1, cx + 1):
                    w.set(x, y, z, "glowstone")
                elif z == base_z + 2 and x == x0 and y == cy:
                    w.set(x, y, z, "glowstone")
                elif z in (base_z + 1, base_z + 2) and y == y0 and x == cx:
                    w.set(x, y, z, None)  # Recessed doorway opening
                else:
                    w.set(x, y, z, "spruce_planks")

    # Front timber porch overhang + corner support posts
    w.set(x0, y0 - 1, base_z + 1, "spruce_log")
    w.set(x0, y0 - 1, base_z + 2, "spruce_log")
    w.set(x0, y0 - 1, base_z + 3, "spruce_log")
    w.set(x1, y0 - 1, base_z + 1, "spruce_log")
    w.set(x1, y0 - 1, base_z + 2, "spruce_log")
    w.set(x1, y0 - 1, base_z + 3, "spruce_log")
    for x in range(x0 - 1, x1 + 2):
        w.set(x, y0 - 1, base_z + 3, "oak_planks")

    # Stepped gabled A-frame snow-draped roof rising along Y
    for step in range(4):
        rz = base_z + 4 + step
        rx0 = x0 - 1 + step
        rx1 = x1 + 1 - step
        for y in range(y0 - 2, y1 + 2):
            w.set(rx0, y, rz, "spruce_planks")
            w.set(rx1, y, rz, "spruce_planks")
            w.set(rx0, y, rz + 1, "snow")
            w.set(rx1, y, rz + 1, "snow")
        # Fill front/back spruce gable triangles
        if step > 0:
            for x in range(rx0 + 1, rx1):
                w.set(x, y0, rz, "spruce_planks")
                w.set(x, y1, rz, "spruce_planks")
    # Cozy attic window on front gable
    w.set(cx, y0, base_z + 5, "glowstone")

    # Cobblestone chimney rising prominently on right front flank above roof ridge
    for z in range(base_z + 1, base_z + 11):
        w.set(x1 - 1, y0 + 1, z, "cobble")

    lanterns = [
        (x0 - 0.1, y0 - 0.75, base_z + 2.65, base_z + 3.0),
        (x1 + 1.1, y0 - 0.75, base_z + 2.65, base_z + 3.0),
    ]
    chimney_top = (x1 - 0.5, y0 + 1.5, base_z + 11.2)
    window_centers = [
        (cx - 0.5, y0 + 0.02, base_z + 2.5),
        (cx + 1.5, y0 + 0.02, base_z + 2.5),
        (cx + 0.5, y0 + 0.02, base_z + 5.5),
    ]
    return lanterns, chimney_top, window_centers


def render_shot_02_frozen_peak(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.30, 0.60, 0.94), world_strength=0.98, exposure=0.16, bloom_threshold=1.02, bloom_strength=0.24)
    setup_outdoor_sky(
        horizon_col=(0.98, 0.80, 0.58),
        mid_col=(0.34, 0.64, 0.96),
        zenith_col=(0.07, 0.22, 0.60),
        strength=0.98,
        z_min=-0.02,
        z_max=0.34,
    )
    col = bpy.context.scene.collection
    mats = build_common_materials()
    cube = create_unit_cube_mesh()
    w = VoxelWorld()

    # Sweeping alpine Frozen Peak downhill slope gently pitched so full horizon/peaks/sky shine!
    for x in range(-22, 23):
        for y in range(-4, 44):
            slope_z = 9.0 - y * 0.28
            bank = (x * x) * 0.022
            noise = math.sin(x * 0.30 + y * 0.17) * 0.30
            z_top = int(round(slope_z + bank + noise))
            if abs(x) <= 3 and 0 <= y <= 26:
                top_blk = "powder_snow" if (x + y) % 2 == 0 else "snow"
            elif abs(x) >= 12:
                top_blk = "packed_ice" if math.sin(x * 0.35 + y * 0.25) > 0.2 else "snow"
            else:
                top_blk = "snow"
            w.set(x, y, z_top, top_blk)
            w.set(x, y, z_top - 1, "packed_ice" if abs(x) >= 9 else "snow")
            w.set(x, y, z_top - 2, "stone")

    # Pitched-roof alpine spruce chalet elevated cleanly above snow line (base_z=3!)
    chalet_lanterns, chimney_top, window_centers = _build_alpine_chalet(w, 7, 25, 3)

    for tx, ty, th in [
        (-9, 12, 7), (-12, 19, 8), (-8, 26, 6), (-15, 29, 8), (-11, 35, 7),
        (11, 11, 6), (13, 18, 7), (15, 26, 7), (16, 33, 8), (-5, 36, 6), (2, 38, 6),
    ]:
        tz = int(round(9.0 - ty * 0.28 + (tx * tx) * 0.022))
        add_spruce_tree(w, tx, ty, tz, height=th)

    w.build(col, cube, mats)
    add_spruce_snow_caps(col, w, mats)

    # Dark oak mullion window crossbars over chalet glowstone windows for crisp MC craftsmanship
    mull_mat = make_emissive_mat("WindowMullion", (0.20, 0.12, 0.06), strength=0.02, roughness=0.8)
    for wx, wy, wz in window_centers:
        for sx, sz in ((1.02, 0.10), (0.10, 1.02)):
            bar = bpy.data.objects.new("WindowBar", create_unit_cube_mesh())
            bar.scale = (sx, 0.08, sz)
            bar.location = (wx, wy - 0.04, wz)
            bar.data.materials.append(mull_mat)
            col.objects.link(bar)

    # Authentic wrought-iron chalet eaves lanterns + bright warm porch bounce + chimney smoke plume
    for lx, ly, lz, ceil_z in chalet_lanterns:
        add_hanging_lantern(col, (lx, ly, lz), ceiling_z=ceil_z, energy=190.0)
    add_light(col, "ChaletPorchWarm", "POINT", (7.5, 21.5, 5.4), (1.0, 0.74, 0.36), energy=240.0, radius=1.2, use_shadow=False)
    smoke_mat = make_emissive_mat("ChaletSmoke", (0.88, 0.90, 0.94), strength=0.14, alpha=0.68, roughness=0.95)
    add_particle_cubes(col, chimney_top, (0.35, 0.10, 1.0), 10, smoke_mat, (0.34, 0.58), 0.42, 5.4, seed=24, lift=1.0)

    # Towering snow-capped Frozen Peak mountain horizon clearly visible inside top 42% of frame!
    add_distant_mountain_range(
        col, mats, cube,
        [
            (-36, 56, -2, 16, 13, 21, 201),
            (-16, 52, -2, 15, 12, 19, 202),
            (4, 58, -2, 18, 14, 24, 203),
            (26, 54, -2, 16, 13, 22, 204),
            (44, 50, -2, 15, 12, 19, 205),
            (-26, 46, -2, 12, 10, 14, 206),
            (20, 46, -2, 12, 10, 15, 207),
        ],
    )
    add_mc_clouds(col, (-44, 44), (26, 66), 22.0, seed=202, color=(0.98, 0.96, 0.94), emission=0.58, alpha=0.88, count=16)
    add_mc_sun(col, (-8.5, 60.0, 18.0), target=(0, 12, 9), size=4.6, color=(1.0, 0.94, 0.74))

    add_light(col, "AlpineSun", "SUN", (0, 0, 22), (1.0, 0.86, 0.66), energy=3.5, rot_deg=(68, 0, 32), use_shadow=True)
    add_light(col, "SkyFill", "AREA", (0, 14, 22), (0.58, 0.78, 1.0), energy=380.0, radius=10.0, rot_deg=(14, 0, 0), use_shadow=False)

    # Higher horizon framing revealing full sky gradient, MC Sun, blocky clouds & snowy peaks!
    cam = add_camera(col, loc=(0.0, 2.2, 11.4), target=(0.8, 24.0, 7.6), lens=19.0, roll_deg=-4.5)

    arm = build_steve_fp_arm(col, "FPSteveArm")
    arm.parent = cam
    arm.location = (0.40, -0.14, -0.90)
    arm.rotation_euler = Euler((math.radians(10.0), math.radians(-16.0), math.radians(154.0)), "XYZ")
    arm.scale = (0.46, 0.46, 0.46)

    fp_shield = build_3d_shield(col, cam, "FPWaxedShield", banner=False, waxed=True)
    fp_shield.location = (-0.48, -0.32, -1.12)
    fp_shield.rotation_euler = Euler((math.radians(-62.0), math.radians(12.0), math.radians(-16.0)), "XYZ")
    fp_shield.scale = (0.42, 0.42, 0.42)

    snow_puff = make_emissive_mat("SnowPuff", (0.94, 0.98, 1.0), strength=0.38, alpha=0.88)
    wax_gold = make_emissive_mat("WaxGold", (1.0, 0.76, 0.18), strength=2.2, alpha=0.95)
    add_particle_cubes(col, (-0.95, 5.2, 8.6), (-0.45, 1.0, -0.22), 34, snow_puff, (0.07, 0.16), 0.9, 5.2, seed=21, lift=0.55)
    add_particle_cubes(col, (0.15, 4.6, 9.0), (0.32, 1.0, -0.18), 18, wax_gold, (0.035, 0.075), 0.8, 3.6, seed=22, lift=0.38)

    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Scene 3: Mineshaft Stairway — Sparks, Translucent Wind Ring & Mob Bowling
# ---------------------------------------------------------------------------


def render_shot_03_mineshaft_sparks(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.018, 0.014, 0.014), world_strength=0.14, exposure=0.46, bloom_threshold=0.92, bloom_strength=0.34)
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
                n = math.sin(x * 0.7 + y * 0.45)
                fblk = "cobble" if n > 0.55 else ("deepslate_bricks" if n < -0.58 else "stone")
                w.set(x, y, step_z, fblk)
                w.set(x, y, step_z - 1, "deepslate")
            if abs(x) >= 5:
                for z in range(step_z, ceil_z + 1):
                    # Diamond ore moved clear of Skeleton skull silhouette
                    if (x, y, z) in {(5, 7, 6), (5, 8, 6), (5, 8, 7), (-5, 11, 5), (-5, 10, 5)}:
                        w.set(x, y, z, "diamond_ore")
                    elif (x, y, z) in {(5, 9, 6), (5, 14, 4), (-5, 14, 4)}:
                        w.set(x, y, z, "iron_ore")
                    else:
                        wn = math.sin(y * 0.38 + z * 0.52 + x * 0.25)
                        w.set(x, y, z, "deepslate_bricks" if wn > 0.52 else ("deepslate" if z <= step_z + 3 else "stone"))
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

    # Lived-in mineshaft props: iron rail track, upper cobwebs, stacked oak barrels
    rail_mat = make_cutout_material("mat_rail_cutout", "rail", roughness=0.45, spec=0.65)
    cobweb_mat = make_cutout_material("mat_cobweb_cutout", "cobweb", roughness=0.90, spec=0.10)
    for ry in range(0, 17):
        rz = max(2, 9 - (ry // 2))
        if ry >= 12:
            rz = 2
        add_cutout_quad(col, f"Rail_{ry}", (-2.5, ry + 0.5, rz + 1.02), (1.0, 1.0), (0.0, 0.0, 0.0), rail_mat)

    for wx, wy, wz, rz_deg in [
        (3.2, 10.5, 5.85, -20.0),
        (-2.4, 10.5, 5.85, 20.0),
        (3.4, 13.0, 5.9, -15.0),
    ]:
        add_cutout_quad(col, f"Cobweb_{wy}_{wx}", (wx, wy, wz), (1.15, 1.15), (90.0, 0.0, rz_deg), cobweb_mat)
        add_cutout_quad(col, f"CobwebX_{wy}_{wx}", (wx, wy, wz), (1.15, 1.15), (90.0, 0.0, rz_deg + 90.0), cobweb_mat)

    add_barrel_prop(col, (3, 15, 3), mats, rot_z_deg=0.0)
    add_barrel_prop(col, (3, 16, 3), mats, rot_z_deg=90.0)
    add_barrel_prop(col, (3, 16, 4), mats, rot_z_deg=0.0)

    # FLUSH-MOUNTED official torch.png wall torches (NO foreground-right cropped torch!)
    for ty, tz in [(5.5, 9.2), (10.5, 5.4)]:
        add_wall_torch(col, (-2.98, ty, tz), rot_deg=(0.0, 24.0, 0.0), energy=42.0)
        add_wall_torch(col, (3.98, ty, tz), rot_deg=(0.0, -24.0, 0.0), energy=42.0)

    add_cave_mist(col, (0.0, 10.0, 5.2), (12.0, 26.0, 11.0), (0.95, 0.56, 0.28), density=0.0065)

    add_light(col, "ShaftKey", "AREA", (-1.8, 16.5, 8.2), (1.0, 0.80, 0.56), energy=295.0, radius=3.5, rot_deg=(-46, 0, -24), use_shadow=True)
    spark_l = add_light(col, "SparkLight", "POINT", (-0.2, 11.4, 3.45), (1.0, 0.52, 0.12), energy=165.0, radius=1.1, use_shadow=False)
    if hasattr(spark_l.data, "specular_factor"):
        spark_l.data.specular_factor = 0.12
    rim_c = add_light(col, "RimCyan", "POINT", (3.2, 15.5, 5.4), (0.38, 0.86, 1.0), energy=135.0, radius=1.5, use_shadow=False)
    if hasattr(rim_c.data, "specular_factor"):
        rim_c.data.specular_factor = 0.25

    # Steve mid-360° Spin-Boost solidly grounded on flat stone landing (step_z=2 -> top=3.0!)
    build_steve_surfer(
        col,
        loc=(-0.55, 13.0, 3.04),
        yaw_deg=14.0,
        slope_pitch_deg=3.0,
        carve_roll_deg=10.0,
        spin_deg=28.0,
        banner=True,
        waxed=False,
        stance_yaw=22.0,
        lean_forward_deg=8.0,
    )

    # Wide soft translucent cyan wind-ribbon ring around Steve
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=10, major_radius=1.55, minor_radius=0.055, location=(-0.55, 13.0, 3.88))
    ring = bpy.context.active_object
    ring.name = "SpinWindRing"
    ring.scale = (1.0, 1.0, 0.42)
    ring.rotation_euler = Euler((math.radians(10.0), math.radians(-8.0), 0.0), "XYZ")
    ring.data.materials.append(make_emissive_mat("WindRingMat", (0.36, 0.90, 1.0), strength=1.8, alpha=0.28, roughness=0.2))

    # Full tumbling Skeleton with outward splayed limbs + clearly visible dark-oak bow!
    build_skeleton_tumbling(col, loc=(1.62, 13.8, 3.72), rot_deg=(-14.0, 26.0, -18.0))

    # Blazing orange-gold spark shower trailing behind shield edge so glacier banner stays readable!
    spark_hot = make_emissive_mat("SparkHot", (1.0, 0.92, 0.32), strength=6.2)
    spark_org = make_emissive_mat("SparkOrg", (1.0, 0.44, 0.06), strength=4.6)
    add_particle_cubes(col, (-0.78, 12.15, 3.16), (-0.42, -1.0, 0.30), 48, spark_hot, (0.055, 0.11), 0.85, 4.6, seed=31, lift=1.05, streak=True)
    add_particle_cubes(col, (-0.88, 12.85, 3.18), (-0.85, -0.35, 0.34), 38, spark_org, (0.060, 0.12), 0.95, 4.4, seed=32, lift=1.10, streak=True)
    add_particle_cubes(col, (-0.48, 11.95, 3.15), (0.38, -1.0, 0.28), 32, spark_org, (0.055, 0.105), 0.80, 4.0, seed=33, lift=0.85, streak=True)

    add_camera(col, loc=(-2.65, 17.6, 5.15), target=(0.40, 12.8, 3.88), lens=24.0, roll_deg=2.5)
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Scene 4: Glacial Lake Hydroplane (Rich Blue Water, Ramp Behind, Dock Ahead!)
# ---------------------------------------------------------------------------


def render_shot_04_hydroplane(out_path: Path) -> None:
    clear_scene()
    setup_render(1920, 1080, samples=48, world_color=(0.28, 0.60, 0.94), world_strength=0.98, exposure=0.20, bloom_threshold=1.05, bloom_strength=0.24)
    setup_outdoor_sky(
        horizon_col=(0.76, 0.91, 1.0),
        mid_col=(0.28, 0.60, 0.96),
        zenith_col=(0.06, 0.24, 0.68),
        strength=0.98,
        z_min=-0.02,
        z_max=0.34,
    )
    col = bpy.context.scene.collection
    mats = build_common_materials()
    cube = create_unit_cube_mesh()
    w = VoxelWorld()

    # Open glacial lake water extending under foreground camera (NO barren foreground snow slab!)
    for x in range(-18, 22):
        for y in range(-10, 38):
            w.set(x, y, -3, "cobble" if (x + y) % 3 == 0 else "dirt")
            w.set(x, y, -2, "packed_ice" if abs(x) > 11 else "dirt")
            w.set(x, y, -1, "water")
            w.set(x, y, 0, "water")

    # Blue-ice & snow launch ramp clearly visible on the RIGHT BEHIND Steve (y = 0..7)
    for x in range(-4, 5):
        for y in range(-2, 8):
            rz = max(0, int(round((7 - y) * 0.56)))
            blk = "blue_ice" if abs(x) <= 2 else "snow"
            for z in range(0, rz + 1):
                w.set(x, y, z, blk)

    # Low far-side glacier shoreline (+X >= 12) & distant bank (y >= 26) so peaks soar clearly overhead!
    for x in range(12, 22):
        for y in range(-10, 38):
            h = 1 + int(math.sin(y * 0.28 + x * 0.20) * 0.8 + max(0, (x - 13) * 0.25))
            for z in range(0, h + 1):
                blk = "snow" if z == h else ("calcite" if math.sin(x * 0.38 + z * 0.45) > 0.15 else "packed_ice")
                w.set(x, y, z, blk)
    for x in range(-18, 12):
        for y in range(26, 38):
            h = 1 + int((y - 26) * 0.25 + math.sin(x * 0.3) * 0.7)
            for z in range(0, h + 1):
                blk = "snow" if z == h else "packed_ice"
                w.set(x, y, z, blk)

    # Detailed oak pier ahead of Steve (y = 17..26, x = -3..3) with pilings & railing posts
    for x in range(-3, 4):
        for y in range(17, 26):
            w.set(x, y, 1, "oak_planks")
    for px, py in [(-3, 17), (3, 17), (-3, 21), (3, 21), (-3, 25), (3, 25)]:
        for z in range(-3, 2):
            w.set(px, py, z, "oak_log")
    for px, py in [(-3, 17), (3, 17), (-3, 24), (3, 24)]:
        w.set(px, py, 2, "oak_log")
        w.set(px, py, 3, "oak_log")

    # Spaced-out spruces framing the towering mountain range (not blocking sky/peaks!)
    for tx, ty, tz, th in [
        (-8, 28, 2, 6), (14, 24, 2, 7), (15, 2, 2, 7), (16, -6, 2, 6), (15, 30, 3, 7),
    ]:
        add_spruce_tree(w, tx, ty, tz, height=th)

    w.build(col, cube, mats)
    add_spruce_snow_caps(col, w, mats)

    # Slim oak horizontal pier rail beams along side edges
    rail_wood_mat = mats["oak_planks"]
    for rx in (-2.5, 3.5):
        beam = bpy.data.objects.new(f"PierRail_{rx}", create_unit_cube_mesh())
        beam.scale = (0.20, 6.4, 0.22)
        beam.location = (rx, 21.0, 2.85)
        beam.data.materials.append(rail_wood_mat)
        col.objects.link(beam)

    # Cleanly placed oak barrels in open view on pier deck (ZERO clipping behind posts!)
    add_barrel_prop(col, (0, 21, 2), mats, rot_z_deg=0.0)
    add_barrel_prop(col, (1, 22, 2), mats, rot_z_deg=90.0)
    add_barrel_prop(col, (1, 22, 3), mats, rot_z_deg=0.0)

    # Authentic wrought-iron lantern.png lanterns resting FLUSH on front pier posts (top of z=3 -> z=4.0!)
    add_post_lantern(col, (-2.5, 17.5, 4.0), energy=110.0)
    add_post_lantern(col, (3.5, 17.5, 4.0), energy=110.0)

    # Full panoramic snow-capped Frozen Peak mountain backdrop soaring into the blue sky!
    add_distant_mountain_range(
        col, mats, cube,
        [
            (32, -8, -1, 13, 12, 18, 401),
            (36, 8, -1, 14, 13, 21, 402),
            (34, 24, -1, 14, 12, 19, 403),
            (32, 38, -1, 13, 12, 16, 404),
            (24, 0, -1, 9, 9, 11, 405),
            (25, 18, -1, 9, 9, 12, 406),
        ],
        add_foothill_spruces=False,
    )
    add_mc_clouds(col, (14, 52), (-20, 48), 16.5, seed=404, color=(0.96, 0.98, 1.0), emission=0.56, alpha=0.88, count=20)
    add_mc_sun(col, (44, 0, 16.5), target=(0, 12, 4), size=5.0, color=(1.0, 0.95, 0.78))

    add_light(col, "GlacierSun", "SUN", (0, 0, 22), (0.98, 0.95, 0.98), energy=3.5, rot_deg=(58, 0, -40), use_shadow=True)
    sky_b = add_light(col, "SkyBounce", "AREA", (0, 12, 16), (0.48, 0.78, 1.0), energy=360.0, radius=8.0, rot_deg=(16, 0, 0), use_shadow=False)
    if hasattr(sky_b.data, "specular_factor"):
        sky_b.data.specular_factor = 0.0

    # Steve skimming LEFT (+Y) toward oak dock, chest & iconic face clearly visible toward camera!
    build_steve_surfer(
        col,
        loc=(0.2, 12.2, 1.06),
        yaw_deg=0.0,
        slope_pitch_deg=-5.0,
        carve_roll_deg=6.0,
        banner=True,
        waxed=True,
        stance_yaw=64.0,
        lean_forward_deg=8.0,
        head_yaw_extra=28.0,
    )

    bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=8, major_radius=0.92, minor_radius=0.032, location=(0.2, 12.0, 1.03))
    ripple = bpy.context.active_object
    ripple.name = "WaterRipple"
    ripple.scale = (1.0, 1.45, 0.25)
    ripple.data.materials.append(make_emissive_mat("RippleMat", (0.78, 0.96, 1.0), strength=0.72, alpha=0.52, roughness=0.1))

    spray_white = make_emissive_mat("SprayWhite", (0.92, 0.98, 1.0), strength=0.50, alpha=0.86)
    spray_cyan = make_emissive_mat("SprayCyan", (0.30, 0.84, 1.0), strength=0.65, alpha=0.82)
    add_particle_cubes(col, (-0.28, 11.4, 1.12), (-0.52, -1.0, 0.28), 32, spray_white, (0.045, 0.115), 0.45, 3.8, seed=41, lift=0.85)
    add_particle_cubes(col, (0.68, 11.4, 1.12), (0.52, -1.0, 0.28), 32, spray_white, (0.045, 0.115), 0.45, 3.8, seed=42, lift=0.85)
    add_particle_cubes(col, (0.2, 10.6, 1.04), (0.0, -1.0, 0.05), 34, spray_cyan, (0.055, 0.125), 0.72, 4.6, seed=43, lift=0.22)

    # Wide hero framing looking slightly UP across smooth blue water -> Steve's face, pier, ramp, peaks, clouds & Sun!
    add_camera(col, loc=(-8.6, 13.2, 3.05), target=(2.4, 12.2, 3.55), lens=18.5, roll_deg=-1.5)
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
