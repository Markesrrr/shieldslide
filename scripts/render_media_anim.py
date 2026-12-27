#!/usr/bin/env python3
"""ShieldSlide v5 Blender 5.3.1 Animation Renderer.
Full visual parity with approved v5 render_media.py screenshots:
  - Fixed outward arm & leg poses on Steve & Skeleton + dark-oak bow prop
  - Official-textured MC 26.4.1 3D torches (torch.png) & wrought-iron lanterns (lantern.png)
  - Outdoor vertical Sky Gradient Shader, 3D blocky MC clouds, glowing square MC Sun & snow-capped peaks
  - Organic 3D-noise Deep Freeze cave (no checkerboard!), face-culled crystal-clear lake water (no striping!)
  - Renders 345 frames (0..344 @ 30 FPS) for:
      trailer: 1920x1080 widescreen
      shorts:  1080x1920 DEDICATED vertical camera (NO blur bars / NO 4:3 crop!)"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import render_media as rm

ROOT = SCRIPT_DIR.parent
FRAMES_TRAILER_DIR = ROOT / "media" / ".tmp_frames_trailer"
FRAMES_SHORTS_DIR = ROOT / "media" / ".tmp_frames_shorts"


def parse_mode() -> str:
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            return args[0]
    return "trailer"


def point_camera(
    cam: bpy.types.Object,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lens: float,
    roll_deg: float = 0.0,
) -> None:
    cam.location = Vector(loc)
    cam.data.lens = lens
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if abs(roll_deg) > 0.01:
        cam.rotation_euler.rotate_axis("Z", math.radians(roll_deg))


def render_act1_deep_freeze(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 0..95 (0.00s-3.20s): Intact uncracked brittle ice bridge -> flip mount at f=20 -> shattering chase!"""
    rm.clear_scene()
    rm.setup_render(
        width, height, samples=24,
        world_color=(0.015, 0.048, 0.105), world_strength=0.22,
        exposure=0.40, bloom_threshold=1.0, bloom_strength=0.26,
    )
    col = bpy.context.scene.collection
    mats = rm.build_common_materials()
    cube = rm.create_unit_cube_mesh()
    w = rm.VoxelWorld()

    # Deep organic Ice Cavern (y = -8..34) with 3D geological noise veins (ZERO checkerboard!)
    for x in range(-12, 13):
        for y in range(-8, 35):
            arch_h = 11 - int(abs(x) * 0.38) + int(math.sin(y * 0.28 + x * 0.20) * 0.9)
            w.set(x, y, -5, "blue_ice" if math.sin(x * 0.3 + y * 0.2) < 0.1 else "packed_ice")
            wall_x = 9 + int(math.sin(y * 0.28) * 1.1)
            if abs(x) >= wall_x:
                for z in range(-4, arch_h + 1):
                    w.set(x, y, z, rm._cave_wall_block(x, y, z))
            w.set(x, y, arch_h, "packed_ice_bricks" if (abs(x) <= 2 and y % 4 == 0) else rm._cave_wall_block(x, y, arch_h))
            w.set(x, y, arch_h + 1, "deepslate")
            if 6 <= abs(x) <= 9:
                lz = 0 if x > 0 else 1
                w.set(x, y, lz, rm._cave_wall_block(x, y, lz))
                w.set(x, y, lz - 1, "blue_ice")

    # Sealed cavern ends far behind chasm & ahead of path
    for x in range(-12, 13):
        for z in range(-5, 13):
            w.set(x, -8, z, rm._cave_wall_block(x, -8, z))
            w.set(x, 34, z, rm._cave_wall_block(x, 34, z))

    # 3 pairs of organic stalagmite columns + vaulted ribs
    for cy in (2, 12, 22):
        for sx in (-1, 1):
            px = sx * 7
            for z in range(-4, 10):
                r = 2 if z <= -1 or z >= 8 else 1
                for dx in range(-r + 1, r):
                    for dy in range(-r + 1, r):
                        if abs(dx) + abs(dy) <= r:
                            w.set(px + dx, cy + dy, z, rm._cave_wall_block(px + dx, cy + dy, z))
        for x in range(-9, 10):
            az = 10 - int(abs(x) * 0.34)
            w.set(x, cy, az, "packed_ice_bricks" if x % 2 == 0 else "calcite")
            w.set(x, cy, az + 1, "packed_ice")

    # Towering chasm stalagmite spires for soaring depth
    for sx, sy, top_z in [(-4, 0, 6), (4, -1, 7), (-4, 8, 5), (5, 16, 6), (-5, 25, 6)]:
        for z in range(-4, top_z + 1):
            w.set(sx, sy, z, "blue_ice" if z < 1 else ("calcite" if z % 3 == 0 else "packed_ice"))
            if z < top_z - 3:
                w.set(sx + (1 if sx < 0 else -1), sy, z, "blue_ice")
                w.set(sx, sy + 1, z, "packed_ice")

    w.build(col, cube, mats)

    # Dynamic brittle ice bridge tiles that start 100% INTACT then crack & fall behind Steve!
    bridge_tiles: list[tuple[int, int, bpy.types.Object, bpy.types.Object]] = []
    crack_mat = rm.make_crack_overlay_mat(7)
    tile_mesh = cube.copy()
    tile_mesh.materials.append(mats["brittle_0"])
    crack_mesh = cube.copy()
    crack_mesh.materials.append(crack_mat)

    for y in range(0, 26):
        cx = int(round(math.sin(y * 0.14) * 1.0))
        for dx in range(-2, 3):
            bx = cx + dx
            t_obj = bpy.data.objects.new(f"br_{bx}_{y}", tile_mesh)
            t_obj.location = (bx + 0.5, y + 0.5, 0.5)
            col.objects.link(t_obj)
            c_obj = bpy.data.objects.new(f"cr_{bx}_{y}", crack_mesh)
            c_obj.location = (bx + 0.5, y + 0.5, 0.52)
            c_obj.scale = (1.01, 1.01, 1.01)
            c_obj.hide_render = True
            col.objects.link(c_obj)
            bridge_tiles.append((bx, y, t_obj, c_obj))

    # Shaded faceted glacial-cyan crystal clusters
    for cx, cy, cz, sc, sd in [
        (-5.2, 4.2, 1.6, 1.15, 1),
        (5.6, 6.8, 1.0, 1.25, 2),
        (-4.9, 13.5, 1.6, 1.15, 3),
        (5.2, 14.5, 1.0, 1.20, 4),
        (-5.0, 22.0, 1.6, 1.25, 5),
        (5.4, 24.5, 1.0, 1.20, 6),
    ]:
        rm.add_crystal_cluster(col, (cx, cy, cz), scale=sc, seed=sd)

    rng = random.Random(2641)
    for _ in range(28):
        ix = rng.randint(-8, 8)
        iy = rng.randint(-2, 28)
        rm.add_icicle(col, ix + 0.5, iy + 0.5, 11 - int(abs(ix) * 0.38) - 0.05, rng.randint(2, 4), mats)

    # Authentic wrought-iron lantern.png hanging lanterns anchored solidly into ceiling!
    rm.add_hanging_lantern(col, (-4.5, 8.5, 5.8), ceiling_z=10.0, energy=125.0)
    rm.add_hanging_lantern(col, (4.5, 16.5, 6.0), ceiling_z=10.0, energy=130.0)
    rm.add_hanging_lantern(col, (-4.6, 24.0, 5.8), ceiling_z=10.0, energy=120.0)
    rm.add_cave_mist(col, (0.0, 13.0, 3.8), (22.0, 40.0, 15.0), (0.28, 0.72, 1.0), density=0.008)

    # Zero specular orb discs on glossy ice from wide soft fill lights!
    cg1 = rm.add_light(col, "ChasmGlow1", "POINT", (0.0, 6.0, -2.5), (0.22, 0.84, 1.0), energy=260.0, radius=3.0, use_shadow=False)
    cg2 = rm.add_light(col, "ChasmGlow2", "POINT", (0.0, 18.0, -2.5), (0.20, 0.78, 1.0), energy=220.0, radius=3.2, use_shadow=False)
    warm_rim = rm.add_light(col, "WarmRim", "POINT", (3.6, 12.0, 3.0), (1.0, 0.74, 0.42), energy=85.0, radius=1.2, use_shadow=False)
    for lg in (cg1, cg2, warm_rim):
        if hasattr(lg.data, "specular_factor"):
            lg.data.specular_factor = 0.0
    key_ice = rm.add_light(col, "KeyIce", "AREA", (-4.8, 16.0, 8.2), (0.84, 0.94, 1.0), energy=400.0, radius=0.65, rot_deg=(46, 0, -24), use_shadow=True)
    if hasattr(key_ice.data, "specular_factor"):
        key_ice.data.specular_factor = 0.25

    steve = rm.build_steve_surfer(col, loc=(0.0, 3.0, 2.0), banner=True, waxed=False, stance_yaw=62.0, lean_forward_deg=8.0)
    shield_obj = next(o for o in col.objects if o.name == "SurfShield")
    frost_root = bpy.data.objects.new("FrostRoot", None)
    col.objects.link(frost_root)
    frost_mat = rm.make_emissive_mat("FrostSprayAnim", (0.86, 0.97, 1.0), strength=0.42, alpha=0.80)
    rm.add_particle_cubes(col, (0.0, -0.75, 0.15), (0.0, -1.0, 0.12), 24, frost_mat, (0.055, 0.135), 0.55, 2.8, seed=11, lift=0.55)
    for o in list(col.objects):
        if o.name.startswith("P_"):
            o.parent = frost_root

    cam = rm.add_camera(col, loc=(-3.6, 9.4, 3.25), target=(0.0, 2.2, 1.85), lens=19.5 if is_shorts else 25.0)
    scene = bpy.context.scene

    for f in range(0, 96):
        if f < 20:
            # Surprise setup: intact bridge! Steve drops in mid-air and flips shield beneath feet!
            mt = f / 19.0
            sx = 0.0
            sy = 2.6 + mt * 2.2
            sz = 2.25 - mt * mt * 1.20
            roll = 0.0
            pitch = -10.0 * (1.0 - mt)
            shield_obj.location = (0.0, 0.0, (1.0 - mt) * 0.65)
            shield_obj.rotation_euler = Euler((math.radians((1.0 - mt) * 85.0), 0.0, 0.0), "XYZ")
            frost_root.hide_render = True
        else:
            st = (f - 20) / 75.0
            sy = 4.8 + st * 14.5
            sx = math.sin(st * math.pi * 2.0) * 1.15
            sz = 1.05
            roll = math.cos(st * math.pi * 2.0) * -12.0
            pitch = 3.0
            shield_obj.location = (0.0, 0.0, 0.0)
            shield_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            frost_root.hide_render = False
            frost_root.location = (sx, sy, sz)
            frost_root.rotation_euler = Euler((0.0, 0.0, math.radians(-roll * 0.8)), "XYZ")

        steve.location = (sx, sy, sz)
        steve.rotation_euler = Euler((math.radians(pitch), math.radians(roll), math.radians(-roll * 0.9)), "XYZ")

        # Update dynamic brittle ice crack + shattering drop behind Steve (only after mount f>=20!)
        for bx, by, t_obj, c_obj in bridge_tiles:
            if f < 20:
                t_obj.location.z = 0.5
                t_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
                c_obj.hide_render = True
                continue
            lag = sy - by
            if lag > 3.6 and abs(bx - sx) <= 1.6:
                drop = min(6.5, (lag - 3.6) * 0.85)
                t_obj.location.z = 0.5 - drop * drop * 0.25
                t_obj.rotation_euler = Euler((drop * 0.14, drop * 0.09, 0.0), "XYZ")
                c_obj.hide_render = False
                c_obj.location.z = t_obj.location.z + 0.02
                c_obj.rotation_euler = t_obj.rotation_euler
            elif lag > 1.3 and abs(bx - sx) <= 1.8:
                t_obj.location.z = 0.5
                t_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
                c_obj.hide_render = False
                c_obj.location.z = 0.52
                c_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            else:
                t_obj.location.z = 0.5
                t_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
                c_obj.hide_render = True

        # Heroic front-3/4 tracking camera showing Steve's face/arms/banner + cracking chasm behind him!
        if is_shorts:
            point_camera(cam, (sx - 2.6, sy + 6.2, 3.65), (sx * 0.7, sy - 0.5, 2.0), lens=19.5, roll_deg=roll * 0.25)
        else:
            point_camera(cam, (sx - 3.6, sy + 6.4, 3.25), (sx * 0.6, sy - 0.8, 1.85), lens=25.0, roll_deg=roll * 0.30)

        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def render_act2_frozen_peak(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 96..185 (3.20s-6.20s): Golden-hour FP downhill snow glide with chalet, peaks, clouds & MC Sun!"""
    rm.clear_scene()
    rm.setup_render(
        width, height, samples=24,
        world_color=(0.30, 0.60, 0.94), world_strength=0.98,
        exposure=0.16, bloom_threshold=1.02, bloom_strength=0.24,
    )
    rm.setup_outdoor_sky(
        horizon_col=(0.98, 0.80, 0.58),
        mid_col=(0.34, 0.64, 0.96),
        zenith_col=(0.07, 0.22, 0.60),
        strength=0.98,
        z_min=-0.02,
        z_max=0.34,
    )
    col = bpy.context.scene.collection
    mats = rm.build_common_materials()
    cube = rm.create_unit_cube_mesh()
    w = rm.VoxelWorld()

    for x in range(-22, 23):
        for y in range(-4, 49):
            slope_z = 9.0 - y * 0.28
            bank = (x * x) * 0.022
            noise = math.sin(x * 0.30 + y * 0.17) * 0.30
            z_top = int(round(slope_z + bank + noise))
            if abs(x) <= 3 and 0 <= y <= 28:
                top_blk = "powder_snow" if (x + y) % 2 == 0 else "snow"
            elif abs(x) >= 12:
                top_blk = "packed_ice" if math.sin(x * 0.35 + y * 0.25) > 0.2 else "snow"
            else:
                top_blk = "snow"
            w.set(x, y, z_top, top_blk)
            w.set(x, y, z_top - 1, "packed_ice" if abs(x) >= 9 else "snow")
            w.set(x, y, z_top - 2, "stone")

    chalet_lanterns, chimney_top, window_centers = rm._build_alpine_chalet(w, 7, 32, 2)

    for tx, ty, th in [
        (-9, 12, 7), (-12, 19, 8), (-8, 26, 6), (-15, 30, 8), (-11, 37, 7),
        (11, 11, 6), (13, 18, 7), (15, 26, 7), (16, 35, 8), (-5, 38, 6), (2, 41, 6),
    ]:
        tz = int(round(9.0 - ty * 0.28 + (tx * tx) * 0.022))
        rm.add_spruce_tree(w, tx, ty, tz, height=th)

    w.build(col, cube, mats)
    rm.add_spruce_snow_caps(col, w, mats)

    # Dark oak window mullions + eaves lanterns + cozy porch warm glow + chimney smoke
    mull_mat = rm.make_emissive_mat("WindowMullion", (0.20, 0.12, 0.06), strength=0.02, roughness=0.8)
    for wx, wy, wz in window_centers:
        for sx, sz in ((1.02, 0.10), (0.10, 1.02)):
            bar = bpy.data.objects.new("WindowBar", rm.create_unit_cube_mesh())
            bar.scale = (sx, 0.08, sz)
            bar.location = (wx, wy - 0.04, wz)
            bar.data.materials.append(mull_mat)
            col.objects.link(bar)

    for lx, ly, lz, ceil_z in chalet_lanterns:
        rm.add_hanging_lantern(col, (lx, ly, lz), ceiling_z=ceil_z, energy=190.0)
    rm.add_light(col, "ChaletPorchWarm", "POINT", (7.5, 28.5, 4.4), (1.0, 0.74, 0.36), energy=240.0, radius=1.2, use_shadow=False)
    smoke_mat = rm.make_emissive_mat("ChaletSmoke", (0.88, 0.90, 0.94), strength=0.14, alpha=0.68, roughness=0.95)
    rm.add_particle_cubes(col, chimney_top, (0.35, 0.10, 1.0), 10, smoke_mat, (0.34, 0.58), 0.42, 5.4, seed=24, lift=1.0)

    # Towering snow-capped Frozen Peak mountain horizon + 3D blocky clouds + glowing square MC Sun!
    rm.add_distant_mountain_range(
        col, mats, cube,
        [
            (-36, 58, -2, 16, 13, 21, 201),
            (-16, 54, -2, 15, 12, 19, 202),
            (4, 60, -2, 18, 14, 24, 203),
            (26, 56, -2, 16, 13, 22, 204),
            (44, 52, -2, 15, 12, 19, 205),
            (-26, 48, -2, 12, 10, 14, 206),
            (20, 48, -2, 12, 10, 15, 207),
        ],
    )
    rm.add_mc_clouds(col, (-44, 44), (26, 68), 22.0, seed=202, color=(0.98, 0.96, 0.94), emission=0.58, alpha=0.88, count=16)
    rm.add_mc_sun(col, (-8.5, 62.0, 18.0), target=(0, 14, 9), size=4.6, color=(1.0, 0.94, 0.74))

    rm.add_light(col, "AlpineSun", "SUN", (0, 0, 22), (1.0, 0.86, 0.66), energy=3.5, rot_deg=(68, 0, 32), use_shadow=True)
    rm.add_light(col, "SkyFill", "AREA", (0, 18, 22), (0.58, 0.78, 1.0), energy=380.0, radius=10.0, rot_deg=(14, 0, 0), use_shadow=False)

    cam = rm.add_camera(col, loc=(0.0, 2.2, 11.4), target=(0.8, 24.0, 7.6), lens=19.0)
    arm = rm.build_steve_fp_arm(col, "FPSteveArm")
    arm.parent = cam
    fp_shield = rm.build_3d_shield(col, cam, "FPWaxedShield", banner=False, waxed=True)

    snow_mat = rm.make_emissive_mat("SnowPuffA", (0.94, 0.98, 1.0), strength=0.38, alpha=0.88)
    wax_mat = rm.make_emissive_mat("WaxGoldA", (1.0, 0.76, 0.18), strength=2.2, alpha=0.95)
    spray_root = bpy.data.objects.new("SprayRoot", None)
    spray_root.parent = cam
    col.objects.link(spray_root)
    rm.add_particle_cubes(col, (-0.65, -0.35, -2.1), (-0.4, 0.2, -1.0), 22, snow_mat, (0.06, 0.14), 0.75, 3.0, seed=21, lift=0.35)
    rm.add_particle_cubes(col, (0.15, -0.25, -1.8), (0.3, 0.2, -1.0), 14, wax_mat, (0.035, 0.07), 0.65, 2.2, seed=22, lift=0.28)
    for o in list(col.objects):
        if o.name.startswith("P_"):
            o.parent = spray_root

    scene = bpy.context.scene
    for f in range(96, 186):
        st = (f - 96) / 89.0
        cy = 2.2 + st * 15.5
        cx = math.sin(st * math.pi * 1.8) * 1.5
        cz = 9.0 - cy * 0.28 + (cx * cx) * 0.022 + 3.0
        roll = math.cos(st * math.pi * 1.8) * -4.8
        point_camera(
            cam,
            (cx, cy, cz),
            (cx + math.sin(st * 2.5) * 1.2, cy + 22.0, cz - 3.8),
            lens=17.5 if is_shorts else 19.0,
            roll_deg=roll,
        )

        rumble = math.sin(f * 1.4) * 0.012
        if is_shorts:
            arm.location = (0.34, -0.22 + rumble, -1.04)
            arm.rotation_euler = Euler((math.radians(10.0), math.radians(-16.0), math.radians(150.0)), "XYZ")
            arm.scale = (0.44, 0.44, 0.44)
            fp_shield.location = (-0.22, -0.38 + rumble, -1.24)
            fp_shield.rotation_euler = Euler((math.radians(-62.0), math.radians(10.0), math.radians(-12.0 - roll)), "XYZ")
            fp_shield.scale = (0.46, 0.46, 0.46)
        else:
            arm.location = (0.40, -0.14 + rumble, -0.90)
            arm.rotation_euler = Euler((math.radians(10.0), math.radians(-16.0), math.radians(154.0)), "XYZ")
            arm.scale = (0.46, 0.46, 0.46)
            fp_shield.location = (-0.48, -0.32 + rumble, -1.12)
            fp_shield.rotation_euler = Euler((math.radians(-62.0), math.radians(12.0), math.radians(-16.0 - roll)), "XYZ")
            fp_shield.scale = (0.42, 0.42, 0.42)

        spray_root.location = (math.sin(f * 0.7) * 0.05, rumble * 2.0, 0.0)
        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def render_act3_mineshaft_sparks(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 186..269 (6.20s-9.00s): Lived-in mineshaft sparks -> f=225 360° Spin-Boost & bow-toting Skeleton bowling!"""
    rm.clear_scene()
    rm.setup_render(
        width, height, samples=24,
        world_color=(0.018, 0.014, 0.014), world_strength=0.14,
        exposure=0.46, bloom_threshold=0.92, bloom_strength=0.34,
    )
    col = bpy.context.scene.collection
    mats = rm.build_common_materials()
    cube = rm.create_unit_cube_mesh()
    w = rm.VoxelWorld()

    for y in range(-4, 24):
        step_z = max(2, 9 - (y // 2))
        if y >= 11:
            step_z = 2
        for x in range(-6, 7):
            ceil_z = step_z + 7
            if abs(x) <= 4:
                n = math.sin(x * 0.7 + y * 0.45)
                fblk = "cobble" if n > 0.55 else ("deepslate_bricks" if n < -0.58 else "stone")
                w.set(x, y, step_z, fblk)
                w.set(x, y, step_z - 1, "deepslate")
            if abs(x) >= 5:
                for z in range(step_z, ceil_z + 1):
                    # Keep glowing diamond ore clear of Skeleton skull silhouette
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

    # Lived-in mineshaft props: iron rail track, upper corner cobwebs, stacked oak barrels
    rail_mat = rm.make_cutout_material("mat_rail_cutout", "rail", roughness=0.45, spec=0.65)
    cobweb_mat = rm.make_cutout_material("mat_cobweb_cutout", "cobweb", roughness=0.90, spec=0.10)
    for ry in range(0, 17):
        rz = max(2, 9 - (ry // 2))
        if ry >= 11:
            rz = 2
        rm.add_cutout_quad(col, f"Rail_{ry}", (-2.5, ry + 0.5, rz + 1.02), (1.0, 1.0), (0.0, 0.0, 0.0), rail_mat)

    for wx, wy, wz, rz_deg in [
        (3.2, 10.5, 5.85, -20.0),
        (-2.4, 10.5, 5.85, 20.0),
        (3.4, 13.0, 5.9, -15.0),
    ]:
        rm.add_cutout_quad(col, f"Cobweb_{wy}_{wx}", (wx, wy, wz), (1.15, 1.15), (90.0, 0.0, rz_deg), cobweb_mat)
        rm.add_cutout_quad(col, f"CobwebX_{wy}_{wx}", (wx, wy, wz), (1.15, 1.15), (90.0, 0.0, rz_deg + 90.0), cobweb_mat)

    rm.add_barrel_prop(col, (3, 15, 3), mats, rot_z_deg=0.0)
    rm.add_barrel_prop(col, (3, 16, 3), mats, rot_z_deg=90.0)
    rm.add_barrel_prop(col, (3, 16, 4), mats, rot_z_deg=0.0)

    # Flush-mounted official torch.png wall torches ONLY at y=5.5 & y=10.5 (NO cropped foreground torch!)
    for ty, tz in [(5.5, 9.2), (10.5, 5.4)]:
        rm.add_wall_torch(col, (-2.98, ty, tz), rot_deg=(0.0, 24.0, 0.0), energy=42.0)
        rm.add_wall_torch(col, (3.98, ty, tz), rot_deg=(0.0, -24.0, 0.0), energy=42.0)

    rm.add_cave_mist(col, (0.0, 10.0, 5.2), (12.0, 26.0, 11.0), (0.95, 0.56, 0.28), density=0.0065)
    rm.add_light(col, "ShaftKey", "AREA", (-1.8, 16.5, 8.2), (1.0, 0.80, 0.56), energy=295.0, radius=3.5, rot_deg=(-46, 0, -24), use_shadow=True)
    spark_lt = rm.add_light(col, "SparkLight", "POINT", (-0.2, 11.4, 3.45), (1.0, 0.52, 0.12), energy=165.0, radius=1.1, use_shadow=False)
    if hasattr(spark_lt.data, "specular_factor"):
        spark_lt.data.specular_factor = 0.12
    rim_c = rm.add_light(col, "RimCyan", "POINT", (3.2, 15.5, 5.4), (0.38, 0.86, 1.0), energy=135.0, radius=1.5, use_shadow=False)
    if hasattr(rim_c.data, "specular_factor"):
        rim_c.data.specular_factor = 0.25

    steve = rm.build_steve_surfer(
        col, loc=(-0.55, 8.0, 5.0), yaw_deg=14.0, banner=True, waxed=False,
        stance_yaw=22.0, lean_forward_deg=8.0,
    )
    shield_obj = next(o for o in col.objects if o.name == "SurfShield")
    skel = rm.build_skeleton_tumbling(col, loc=(1.15, 13.6, 3.02), rot_deg=(0.0, 0.0, 180.0))

    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=10, major_radius=1.50, minor_radius=0.052, location=(-0.55, 13.0, 3.88))
    ring = bpy.context.active_object
    ring.name = "SpinWindRing"
    ring.data.materials.append(rm.make_emissive_mat("WindRingMat", (0.36, 0.90, 1.0), strength=1.8, alpha=0.28, roughness=0.2))

    # Spark emitters shifted slightly behind shield tail so glacier banner stays readable!
    spark_root = bpy.data.objects.new("SparkRoot", None)
    col.objects.link(spark_root)
    spark_hot = rm.make_emissive_mat("SparkHot", (1.0, 0.92, 0.32), strength=6.2)
    spark_org = rm.make_emissive_mat("SparkOrg", (1.0, 0.44, 0.06), strength=4.6)
    rm.add_particle_cubes(col, (-0.25, -0.45, 0.14), (-0.88, -0.45, 0.30), 28, spark_hot, (0.055, 0.11), 0.72, 3.8, seed=31, lift=0.95, streak=True)
    rm.add_particle_cubes(col, (-0.15, -0.45, 0.14), (0.85, -0.35, 0.28), 24, spark_hot, (0.055, 0.11), 0.72, 3.4, seed=32, lift=0.90, streak=True)
    rm.add_particle_cubes(col, (-0.30, -0.35, 0.12), (-0.42, -1.0, 0.28), 24, spark_org, (0.060, 0.12), 0.85, 3.8, seed=33, lift=0.85, streak=True)
    rm.add_particle_cubes(col, (0.05, -0.35, 0.12), (0.38, -1.0, 0.26), 22, spark_org, (0.060, 0.12), 0.80, 3.6, seed=34, lift=0.80, streak=True)
    for o in list(col.objects):
        if o.name.startswith("P_"):
            o.parent = spark_root

    cam = rm.add_camera(col, loc=(-2.65, 17.6, 5.15), target=(0.40, 12.6, 3.88), lens=19.0 if is_shorts else 24.0)
    scene = bpy.context.scene

    for f in range(186, 270):
        st = (f - 186) / 83.0
        sy = 7.4 + st * 7.6
        sx = -0.55 + st * 0.25
        sz = max(3.04, 9.0 - (sy // 2) + 1.04) if sy < 11.2 else 3.04
        slope_p = 14.0 if sy < 11.2 else 2.0

        # Beat at f=225: 360° spin boost!
        spin_deg = 0.0
        if 225 <= f <= 245:
            spin_t = (f - 225) / 20.0
            spin_deg = spin_t * 360.0
            ring.hide_render = False
            ring.location = (sx, sy, sz + 0.88)
            sc = 0.85 + spin_t * 0.95
            ring.scale = (sc, sc, 0.40)
            ring.rotation_euler = Euler((math.radians(8.0), math.radians(-8.0), math.radians(spin_deg)), "XYZ")
        else:
            ring.hide_render = True

        steve.location = (sx, sy, sz)
        steve.rotation_euler = Euler((math.radians(slope_p), math.radians(9.0), math.radians(14.0 + spin_deg)), "XYZ")
        shield_obj.rotation_euler = Euler((0.0, 0.0, math.radians(spin_deg * 0.25)), "XYZ")

        spark_root.location = (sx, sy, sz)
        spark_lt.location = (sx - 0.1, sy - 0.7, sz + 0.45)

        # Skeleton stands until hit at f=228 -> tumbles violently sideways with visible bow!
        if f < 228:
            skel.location = (1.15, 13.6, 3.02)
            skel.rotation_euler = Euler((0.0, 0.0, math.radians(180.0)), "XYZ")
        else:
            ht = (f - 228) / 41.0
            skel.location = (
                1.15 + ht * 1.90,
                13.6 + ht * 1.00,
                3.02 + math.sin(min(1.0, ht * 1.3) * math.pi) * 1.05,
            )
            skel.rotation_euler = Euler(
                (math.radians(-14.0 - ht * 130.0), math.radians(26.0 + ht * 155.0), math.radians(180.0 - ht * 115.0)),
                "XYZ",
            )

        if is_shorts:
            point_camera(cam, (-2.35, 17.8, 5.15), (0.40, 12.6 + st * 1.1, 4.05), lens=19.0, roll_deg=2.2)
        else:
            point_camera(cam, (-2.65, 17.6, 5.15), (0.40, 12.6 + st * 0.9, 3.88), lens=24.0, roll_deg=2.5)

        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def render_act4_hydroplane(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 270..344 (9.00s-11.50s): Down blue-ice ramp & hydroplane across smooth water toward oak pier + peaks!"""
    rm.clear_scene()
    rm.setup_render(
        width, height, samples=24,
        world_color=(0.28, 0.60, 0.94), world_strength=0.98,
        exposure=0.20, bloom_threshold=1.05, bloom_strength=0.24,
    )
    rm.setup_outdoor_sky(
        horizon_col=(0.76, 0.91, 1.0),
        mid_col=(0.28, 0.60, 0.96),
        zenith_col=(0.06, 0.24, 0.68),
        strength=0.98,
        z_min=-0.02,
        z_max=0.34,
    )
    col = bpy.context.scene.collection
    mats = rm.build_common_materials()
    cube = rm.create_unit_cube_mesh()
    w = rm.VoxelWorld()

    # Open crystal-clear translucent lake water (face-culled automatically by v5 VoxelWorld.build!)
    for x in range(-18, 22):
        for y in range(-10, 38):
            w.set(x, y, -3, "cobble" if (x + y) % 3 == 0 else "dirt")
            w.set(x, y, -2, "packed_ice" if abs(x) > 11 else "dirt")
            w.set(x, y, -1, "water")
            w.set(x, y, 0, "water")

    # Blue-ice & snow launch ramp on RIGHT (y = -2..7)
    for x in range(-4, 5):
        for y in range(-2, 8):
            rz = max(0, int(round((7 - y) * 0.56)))
            for z in range(0, rz + 1):
                w.set(x, y, z, "blue_ice" if abs(x) <= 2 else "snow")

    # Low far-side glacier shoreline (+X >= 12) & distant bank (y >= 26)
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
                w.set(x, y, z, "snow" if z == h else "packed_ice")

    # Detailed oak pier ahead of Steve (y = 17..26, x = -3..3)
    for x in range(-3, 4):
        for y in range(17, 26):
            w.set(x, y, 1, "oak_planks")
    for px, py in [(-3, 17), (3, 17), (-3, 21), (3, 21), (-3, 25), (3, 25)]:
        for z in range(-3, 2):
            w.set(px, py, z, "oak_log")
    for px, py in [(-3, 17), (3, 17), (-3, 24), (3, 24)]:
        w.set(px, py, 2, "oak_log")
        w.set(px, py, 3, "oak_log")

    for tx, ty, tz, th in [
        (-8, 28, 2, 6), (14, 24, 2, 7), (15, 2, 2, 7), (16, -6, 2, 6), (15, 30, 3, 7),
    ]:
        rm.add_spruce_tree(w, tx, ty, tz, height=th)

    w.build(col, cube, mats)
    rm.add_spruce_snow_caps(col, w, mats)

    for rx in (-2.5, 3.5):
        beam = bpy.data.objects.new(f"PierRail_{rx}", rm.create_unit_cube_mesh())
        beam.scale = (0.20, 6.4, 0.22)
        beam.location = (rx, 21.0, 2.85)
        beam.data.materials.append(mats["oak_planks"])
        col.objects.link(beam)

    rm.add_barrel_prop(col, (0, 21, 2), mats, rot_z_deg=0.0)
    rm.add_barrel_prop(col, (1, 22, 2), mats, rot_z_deg=90.0)
    rm.add_barrel_prop(col, (1, 22, 3), mats, rot_z_deg=0.0)

    rm.add_post_lantern(col, (-2.5, 17.5, 4.0), energy=110.0)
    rm.add_post_lantern(col, (3.5, 17.5, 4.0), energy=110.0)

    rm.add_distant_mountain_range(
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
    rm.add_mc_clouds(col, (14, 52), (-20, 48), 16.5, seed=404, color=(0.96, 0.98, 1.0), emission=0.56, alpha=0.88, count=20)
    rm.add_mc_sun(col, (44, 0, 16.5), target=(0, 12, 4), size=5.0, color=(1.0, 0.95, 0.78))

    rm.add_light(col, "GlacierSun", "SUN", (0, 0, 22), (0.98, 0.95, 0.98), energy=3.5, rot_deg=(58, 0, -40), use_shadow=True)
    sky_b = rm.add_light(col, "SkyBounce", "AREA", (0, 12, 16), (0.48, 0.78, 1.0), energy=360.0, radius=8.0, rot_deg=(16, 0, 0), use_shadow=False)
    if hasattr(sky_b.data, "specular_factor"):
        sky_b.data.specular_factor = 0.0

    steve = rm.build_steve_surfer(
        col, loc=(0.2, 6.0, 2.0), yaw_deg=0.0, banner=True, waxed=True,
        stance_yaw=64.0, lean_forward_deg=8.0, head_yaw_extra=28.0,
    )
    bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=8, major_radius=0.92, minor_radius=0.032, location=(0.2, 12.0, 1.03))
    ripple = bpy.context.active_object
    ripple.data.materials.append(rm.make_emissive_mat("RippleMat", (0.78, 0.96, 1.0), strength=0.72, alpha=0.52, roughness=0.1))

    spray_root = bpy.data.objects.new("HydroSpray", None)
    col.objects.link(spray_root)
    sp_w = rm.make_emissive_mat("SprayWhiteA", (0.92, 0.98, 1.0), strength=0.50, alpha=0.86)
    sp_c = rm.make_emissive_mat("SprayCyanA", (0.30, 0.84, 1.0), strength=0.65, alpha=0.82)
    rm.add_particle_cubes(col, (-0.45, -0.7, 0.08), (-0.52, -1.0, 0.28), 22, sp_w, (0.045, 0.11), 0.40, 3.4, seed=41, lift=0.80)
    rm.add_particle_cubes(col, (0.45, -0.7, 0.08), (0.52, -1.0, 0.28), 22, sp_w, (0.045, 0.11), 0.40, 3.4, seed=42, lift=0.80)
    rm.add_particle_cubes(col, (0.0, -1.2, 0.02), (0.0, -1.0, 0.05), 22, sp_c, (0.05, 0.12), 0.62, 4.0, seed=43, lift=0.22)
    for o in list(col.objects):
        if o.name.startswith("P_"):
            o.parent = spray_root

    cam = rm.add_camera(col, loc=(-8.6, 13.2, 3.05), target=(2.4, 12.2, 3.55), lens=17.5 if is_shorts else 18.5)
    scene = bpy.context.scene

    for f in range(270, 345):
        st = (f - 270) / 74.0
        sy = 4.6 + st * 12.0
        sx = 0.2 + math.sin(st * math.pi) * 0.35
        if sy < 7.8:
            rz = max(1.06, (7.8 - sy) * 0.56 + 1.06)
            sz = rz
            pitch = -24.0
            ripple.hide_render = True
        else:
            bounce = abs(math.sin((f - 286) * 0.42)) * 0.14
            sz = 1.05 + bounce
            pitch = -5.0 + math.sin(f * 0.35) * 2.0
            ripple.hide_render = False
            ripple.location = (sx, sy - 0.1, 1.03)
            rsc = 0.85 + abs(math.sin(f * 0.42)) * 0.35
            ripple.scale = (rsc, rsc * 1.45, 0.25)

        steve.location = (sx, sy, sz)
        steve.rotation_euler = Euler((math.radians(pitch), math.radians(6.0), 0.0), "XYZ")
        spray_root.location = (sx, sy, sz)

        if is_shorts:
            point_camera(cam, (-7.8, max(8.5, sy - 0.4), 3.05), (2.4, sy + 0.6, 3.65), lens=17.5, roll_deg=-1.5)
        else:
            point_camera(cam, (-8.6, 13.2, 3.05), (2.4, 12.2, 3.55), lens=18.5, roll_deg=-1.5)

        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def main() -> None:
    mode = parse_mode()
    act_map = {
        "act1_trailer": (render_act1_deep_freeze, FRAMES_TRAILER_DIR, 1920, 1080, False),
        "act2_trailer": (render_act2_frozen_peak, FRAMES_TRAILER_DIR, 1920, 1080, False),
        "act3_trailer": (render_act3_mineshaft_sparks, FRAMES_TRAILER_DIR, 1920, 1080, False),
        "act4_trailer": (render_act4_hydroplane, FRAMES_TRAILER_DIR, 1920, 1080, False),
        "act1_shorts": (render_act1_deep_freeze, FRAMES_SHORTS_DIR, 1080, 1920, True),
        "act2_shorts": (render_act2_frozen_peak, FRAMES_SHORTS_DIR, 1080, 1920, True),
        "act3_shorts": (render_act3_mineshaft_sparks, FRAMES_SHORTS_DIR, 1080, 1920, True),
        "act4_shorts": (render_act4_hydroplane, FRAMES_SHORTS_DIR, 1080, 1920, True),
    }
    if mode in act_map:
        fn, out_dir, w, h, is_shorts = act_map[mode]
        out_dir.mkdir(parents=True, exist_ok=True)
        fn(out_dir, w, h, is_shorts)
        print(f"[{mode}] complete")
        return
    if mode == "trailer":
        out_dir, w, h, is_shorts = FRAMES_TRAILER_DIR, 1920, 1080, False
    elif mode == "shorts":
        out_dir, w, h, is_shorts = FRAMES_SHORTS_DIR, 1080, 1920, True
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    out_dir.mkdir(parents=True, exist_ok=True)
    render_act1_deep_freeze(out_dir, w, h, is_shorts)
    print(f"[{mode}] Act 1 complete (0..95)")
    render_act2_frozen_peak(out_dir, w, h, is_shorts)
    print(f"[{mode}] Act 2 complete (96..185)")
    render_act3_mineshaft_sparks(out_dir, w, h, is_shorts)
    print(f"[{mode}] Act 3 complete (186..269)")
    render_act4_hydroplane(out_dir, w, h, is_shorts)
    print(f"[{mode}] Act 4 complete (270..344)")


if __name__ == "__main__":
    main()
