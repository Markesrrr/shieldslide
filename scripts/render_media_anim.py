#!/usr/bin/env python3
"""ShieldSlide v4 Blender 5.3.1 Animation Renderer.
Reuses verified render_media.py rigs & materials to build each scene ONCE
and render 345 frames (0..344 @ 30 FPS) for:
  - trailer: 1920x1080 widescreen
  - shorts:  1080x1920 DEDICATED vertical camera (NO blur bars / NO 4:3 crop!)"""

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


def point_camera(cam: bpy.types.Object, loc: tuple[float, float, float], target: tuple[float, float, float], lens: float, roll_deg: float = 0.0) -> None:
    cam.location = Vector(loc)
    cam.data.lens = lens
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if abs(roll_deg) > 0.01:
        cam.rotation_euler.rotate_axis("Z", math.radians(roll_deg))


def render_act1_deep_freeze(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 0..95 (0.00s-3.20s): Intact uncracked brittle ice bridge -> flip mount at f=20 -> shattering chase!"""
    rm.clear_scene()
    rm.setup_render(width, height, samples=24, world_color=(0.018, 0.052, 0.11), world_strength=0.22, exposure=0.40, bloom_threshold=1.0, bloom_strength=0.28)
    col = bpy.context.scene.collection
    mats = rm.build_common_materials()
    cube = rm.create_unit_cube_mesh()
    w = rm.VoxelWorld()

    for x in range(-12, 13):
        for y in range(-6, 30):
            arch_h = 11 - int(abs(x) * 0.40) + int(math.sin(y * 0.35 + x * 0.22) * 0.9)
            w.set(x, y, -4, "blue_ice" if (x + y) % 3 == 0 else "packed_ice")
            if abs(x) >= 9 + int(math.sin(y * 0.35) * 1.1):
                for z in range(-3, arch_h + 1):
                    w.set(x, y, z, "calcite" if (x + y + z) % 3 == 0 else ("blue_ice" if z < 2 else "packed_ice"))
            w.set(x, y, arch_h, "packed_ice_bricks" if y % 4 == 0 else "packed_ice")
            w.set(x, y, arch_h + 1, "deepslate")
            if 6 <= abs(x) <= 9:
                lz = 0 if x > 0 else 1
                w.set(x, y, lz, "calcite" if (x + y) % 2 == 0 else "packed_ice")
    for x in range(-12, 13):
        for z in range(-4, 13):
            w.set(x, 30, z, "blue_ice" if z < 3 else "packed_ice")
    w.build(col, cube, mats)

    # Dynamic brittle ice bridge tiles that start 100% INTACT then crack & fall behind Steve!
    bridge_tiles: list[tuple[int, int, bpy.types.Object, bpy.types.Object]] = []
    crack_mat = rm.make_crack_overlay_mat(7)
    tile_mesh = cube.copy()
    tile_mesh.materials.append(mats["brittle_0"])
    crack_mesh = cube.copy()
    crack_mesh.materials.append(crack_mat)

    for y in range(0, 24):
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

    for cx, cy, cz, sc, sd in [(-6.8, 7.5, 2.0, 1.25, 1), (-6.8, 15.0, 2.0, 1.45, 2), (6.8, 6.5, 1.0, 1.2, 3), (6.8, 16.5, 1.0, 1.35, 4)]:
        rm.add_crystal_cluster(col, (cx, cy, cz), scale=sc, seed=sd)
    rng = random.Random(2641)
    for _ in range(22):
        ix = rng.randint(-8, 8)
        iy = rng.randint(2, 24)
        rm.add_icicle(col, ix + 0.5, iy + 0.5, 11 - int(abs(ix) * 0.40) - 0.05, rng.randint(2, 3), mats)
    rm.add_hanging_lantern(col, (-4.6, 10.5, 5.6), energy=150.0)
    rm.add_hanging_lantern(col, (4.8, 19.5, 5.8), energy=140.0)
    rm.add_cave_mist(col, (0.0, 12.0, 3.8), (22.0, 30.0, 14.0), (0.34, 0.78, 1.0), density=0.008)
    rm.add_light(col, "ChasmGlow1", "POINT", (0.0, 5.0, -2.2), (0.24, 0.85, 1.0), energy=290.0, radius=3.0, use_shadow=False)
    rm.add_light(col, "ChasmGlow2", "POINT", (0.0, 16.0, -2.2), (0.22, 0.82, 1.0), energy=200.0, radius=3.0, use_shadow=False)
    rm.add_light(col, "KeyIce", "AREA", (-5.5, 12.0, 7.6), (0.80, 0.94, 1.0), energy=380.0, radius=3.5, rot_deg=(48, 0, -28), use_shadow=True)

    steve = rm.build_steve_surfer(col, loc=(0.0, 3.0, 2.0), banner=True, waxed=False)
    shield_obj = next(o for o in col.objects if o.name == "SurfShield")
    frost_root = bpy.data.objects.new("FrostRoot", None)
    col.objects.link(frost_root)
    frost_mat = rm.make_emissive_mat("FrostSprayAnim", (0.86, 0.97, 1.0), strength=0.45, alpha=0.80)
    rm.add_particle_cubes(col, (0.0, -0.7, 0.15), (0.0, -1.0, 0.12), 20, frost_mat, (0.06, 0.15), 0.55, 2.6, seed=11, lift=0.55)
    for o in list(col.objects):
        if o.name.startswith("P_"):
            o.parent = frost_root

    cam = rm.add_camera(col, loc=(-3.5, -1.0, 3.2), target=(0.0, 4.0, 1.8), lens=21.0 if is_shorts else 26.0)
    scene = bpy.context.scene

    for f in range(0, 96):
        t = f / 95.0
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

        if is_shorts:
            point_camera(cam, (sx - 2.6, sy - 6.8, 3.6), (sx, sy + 1.2, 1.9), lens=20.0, roll_deg=roll * 0.28)
        else:
            point_camera(cam, (sx - 3.5, sy - 7.4, 3.35), (sx * 0.6, sy + 0.8, 1.75), lens=26.0, roll_deg=roll * 0.35)

        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def render_act2_frozen_peak(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 96..185 (3.20s-6.20s): Exhilarating 1st-person downhill snow glide with waxed shield!"""
    rm.clear_scene()
    rm.setup_render(width, height, samples=24, world_color=(0.05, 0.13, 0.34), world_strength=0.58, exposure=0.22, bloom_threshold=1.02, bloom_strength=0.26)
    col = bpy.context.scene.collection
    mats = rm.build_common_materials()
    cube = rm.create_unit_cube_mesh()
    w = rm.VoxelWorld()

    for x in range(-18, 19):
        for y in range(-4, 46):
            slope_z = 11.0 - y * 0.36
            bank = (x * x) * 0.026
            noise = math.sin(x * 0.32 + y * 0.18) * 0.30
            z_top = int(round(slope_z + bank + noise))
            top_blk = "powder_snow" if (abs(x) <= 3 and (x + y) % 2 == 0) else ("packed_ice" if abs(x) >= 11 and (x + y) % 3 == 0 else "snow")
            w.set(x, y, z_top, top_blk)
            w.set(x, y, z_top - 1, "packed_ice" if abs(x) >= 8 else "snow")
            w.set(x, y, z_top - 2, "stone")

    lx, ly, lz = 5, 34, -1
    w.fill(lx - 2, lx + 2, ly - 2, ly + 2, lz, lz + 3, "oak_planks")
    w.fill(lx - 3, lx + 3, ly - 3, ly + 3, lz + 4, lz + 4, "snow")
    w.carve_box(lx - 1, lx + 1, ly - 2, ly - 2, lz + 1, lz + 2)
    for tx, ty in [(-8, 12), (-10, 21), (-7, 29), (8, 10), (10, 19), (11, 27), (-4, 38), (2, 40)]:
        rm.add_spruce_tree(w, tx, ty, int(round(11.0 - ty * 0.36 + (tx * tx) * 0.026)), height=7)
    w.build(col, cube, mats)
    rm.add_hanging_lantern(col, (lx + 0.5, ly - 2.6, lz + 2.8), energy=280.0)
    rm.add_hanging_lantern(col, (lx - 1.8, ly - 2.6, lz + 2.5), energy=240.0)
    rm.add_light(col, "AlpineSun", "SUN", (0, 0, 22), (1.0, 0.85, 0.65), energy=3.4, rot_deg=(70, 0, 34), use_shadow=True)
    rm.add_light(col, "SkyFill", "AREA", (0, 18, 22), (0.48, 0.74, 1.0), energy=480.0, radius=10.0, rot_deg=(12, 0, 0), use_shadow=False)

    cam = rm.add_camera(col, loc=(0.0, 2.0, 13.5), target=(0.8, 22.0, 4.2), lens=21.0)
    arm = rm.build_steve_fp_arm(col, "FPSteveArm")
    arm.parent = cam
    fp_shield = rm.build_3d_shield(col, cam, "FPWaxedShield", banner=False, waxed=True)

    snow_mat = rm.make_emissive_mat("SnowPuffA", (0.94, 0.98, 1.0), strength=0.45, alpha=0.88)
    wax_mat = rm.make_emissive_mat("WaxGoldA", (1.0, 0.80, 0.22), strength=2.8, alpha=0.95)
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
        cy = 2.0 + st * 17.5
        cx = math.sin(st * math.pi * 1.8) * 1.6
        cz = 11.0 - cy * 0.36 + (cx * cx) * 0.026 + 3.2
        roll = math.cos(st * math.pi * 1.8) * -5.8
        point_camera(cam, (cx, cy, cz), (cx + math.sin(st * 3.0) * 1.2, cy + 20.0, cz - 8.6), lens=18.0 if is_shorts else 21.0, roll_deg=roll)

        rumble = math.sin(f * 1.4) * 0.014
        if is_shorts:
            arm.location = (0.34, -0.14 + rumble, -0.96)
            arm.rotation_euler = Euler((math.radians(10.0), math.radians(-16.0), math.radians(150.0)), "XYZ")
            arm.scale = (0.58, 0.58, 0.58)
            fp_shield.location = (-0.18, -0.34 + rumble, -1.16)
            fp_shield.rotation_euler = Euler((math.radians(-62.0), math.radians(10.0), math.radians(-12.0 - roll)), "XYZ")
            fp_shield.scale = (0.56, 0.56, 0.56)
        else:
            arm.location = (0.30, -0.04 + rumble, -0.78)
            arm.rotation_euler = Euler((math.radians(10.0), math.radians(-16.0), math.radians(154.0)), "XYZ")
            arm.scale = (0.64, 0.64, 0.64)
            fp_shield.location = (-0.42, -0.25 + rumble, -1.04)
            fp_shield.rotation_euler = Euler((math.radians(-62.0), math.radians(12.0), math.radians(-16.0 - roll)), "XYZ")
            fp_shield.scale = (0.52, 0.52, 0.52)

        spray_root.location = (math.sin(f * 0.7) * 0.05, rumble * 2.0, 0.0)
        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def render_act3_mineshaft_sparks(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 186..269 (6.20s-9.00s): Sparking descent -> f=225 360° Spin-Boost & Skeleton Mob Bowling!"""
    rm.clear_scene()
    rm.setup_render(width, height, samples=24, world_color=(0.018, 0.014, 0.014), world_strength=0.14, exposure=0.46, bloom_threshold=0.92, bloom_strength=0.36)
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
                w.set(x, y, step_z, "stone" if (x + y) % 3 != 0 else "cobble")
                w.set(x, y, step_z - 1, "deepslate")
            if abs(x) >= 5:
                for z in range(step_z, ceil_z + 1):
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
        rm.add_wall_torch(col, (tx, ty, tz), rot_deg=(0, 18 if tx < 0 else -18, 0))
    rm.add_cave_mist(col, (0.0, 10.0, 5.2), (12.0, 26.0, 11.0), (0.95, 0.56, 0.28), density=0.007)
    rm.add_light(col, "ShaftKey", "AREA", (-1.8, 16.5, 8.2), (1.0, 0.80, 0.56), energy=320.0, radius=3.5, rot_deg=(-46, 0, -24), use_shadow=True)
    spark_lt = rm.add_light(col, "SparkLight", "POINT", (0.1, 11.0, 3.6), (1.0, 0.54, 0.12), energy=260.0, radius=1.2, use_shadow=False)
    rm.add_light(col, "RimCyan", "POINT", (3.2, 15.5, 5.4), (0.38, 0.86, 1.0), energy=150.0, radius=1.5, use_shadow=False)

    steve = rm.build_steve_surfer(col, loc=(-0.55, 8.0, 5.0), yaw_deg=14.0, banner=True, waxed=False)
    shield_obj = next(o for o in col.objects if o.name == "SurfShield")
    skel = rm.build_skeleton_tumbling(col, loc=(0.55, 13.6, 3.0), rot_deg=(0.0, 0.0, 180.0))

    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=10, major_radius=1.50, minor_radius=0.052, location=(-0.55, 13.0, 3.88))
    ring = bpy.context.active_object
    ring.name = "SpinWindRing"
    ring.data.materials.append(rm.make_emissive_mat("WindRingMat", (0.36, 0.90, 1.0), strength=2.0, alpha=0.30, roughness=0.2))

    spark_root = bpy.data.objects.new("SparkRoot", None)
    col.objects.link(spark_root)
    spark_hot = rm.make_emissive_mat("SparkHot", (1.0, 0.92, 0.30), strength=7.2)
    spark_org = rm.make_emissive_mat("SparkOrg", (1.0, 0.44, 0.05), strength=5.4)
    # Camera looks from +Y toward -Y: spray sparks BOTH backward AND wide radially sideways so they blaze clearly!
    rm.add_particle_cubes(col, (0.0, 0.0, 0.14), (-1.0, 0.25, 0.32), 28, spark_hot, (0.065, 0.13), 0.75, 3.6, seed=31, lift=0.95, streak=True)
    rm.add_particle_cubes(col, (0.0, 0.0, 0.14), (1.0, 0.25, 0.30), 28, spark_hot, (0.065, 0.13), 0.75, 3.6, seed=32, lift=0.95, streak=True)
    rm.add_particle_cubes(col, (0.0, 0.25, 0.12), (-0.45, 0.85, 0.26), 24, spark_org, (0.070, 0.135), 0.85, 3.2, seed=33, lift=0.80, streak=True)
    rm.add_particle_cubes(col, (0.0, 0.25, 0.12), (0.45, 0.85, 0.26), 24, spark_org, (0.070, 0.135), 0.85, 3.2, seed=34, lift=0.80, streak=True)
    for o in list(col.objects):
        if o.name.startswith("P_"):
            o.parent = spark_root

    cam = rm.add_camera(col, loc=(-3.25, 18.8, 5.45), target=(0.35, 13.0, 3.85), lens=25.0)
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
        steve.rotation_euler = Euler((math.radians(slope_p), math.radians(9.0), math.radians(12.0 + spin_deg)), "XYZ")
        shield_obj.rotation_euler = Euler((0.0, 0.0, math.radians(spin_deg * 0.25)), "XYZ")

        spark_root.location = (sx, sy, sz)
        spark_lt.location = (sx, sy - 0.6, sz + 0.6)

        # Skeleton stands until hit at f=228 -> tumbles violently sideways!
        if f < 228:
            skel.location = (0.65, 13.6, 3.02)
            skel.rotation_euler = Euler((0.0, 0.0, math.radians(180.0)), "XYZ")
        else:
            ht = (f - 228) / 41.0
            skel.location = (0.65 + ht * 2.15, 13.6 + ht * 1.4, 3.02 + math.sin(min(1.0, ht * 1.3) * math.pi) * 1.15)
            skel.rotation_euler = Euler((math.radians(-ht * 165.0), math.radians(ht * 210.0), math.radians(180.0 - ht * 120.0)), "XYZ")

        if is_shorts:
            point_camera(cam, (-2.6, 18.8, 5.2), (0.35, 12.6 + st * 1.2, 4.1), lens=19.5, roll_deg=2.5)
        else:
            point_camera(cam, (-3.25, 18.8, 5.45), (0.35, 12.8 + st * 0.9, 3.9), lens=25.0, roll_deg=3.0)

        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def render_act4_hydroplane(out_dir: Path, width: int, height: int, is_shorts: bool) -> None:
    """Frames 270..344 (9.00s-11.50s): Down the blue-ice ramp & hydroplane skim across glacial water to oak dock!"""
    rm.clear_scene()
    rm.setup_render(width, height, samples=24, world_color=(0.08, 0.22, 0.48), world_strength=0.56, exposure=0.26, bloom_threshold=1.05, bloom_strength=0.24)
    col = bpy.context.scene.collection
    mats = rm.build_common_materials()
    cube = rm.create_unit_cube_mesh()
    w = rm.VoxelWorld()

    for x in range(-18, 19):
        for y in range(-6, 36):
            w.set(x, y, -3, "cobble" if (x + y) % 3 == 0 else "dirt")
            w.set(x, y, -2, "packed_ice" if abs(x) > 11 else "dirt")
            w.set(x, y, -1, "water")
            w.set(x, y, 0, "water")
    for x in range(-4, 5):
        for y in range(-2, 8):
            rz = max(0, int(round((7 - y) * 0.56)))
            for z in range(0, rz + 1):
                w.set(x, y, z, "blue_ice" if abs(x) <= 2 else "snow")
    for x in range(-18, 19):
        for y in range(-6, 36):
            if abs(x) >= 11 or y >= 26:
                h = 2 + int(max(0, (abs(x) - 11) * 0.65) + math.sin(y * 0.3 + x * 0.2) * 1.4)
                if y >= 26:
                    h = max(h, 2 + int((y - 26) * 0.7))
                for z in range(0, h + 1):
                    w.set(x, y, z, "snow" if z == h else ("calcite" if (x + y + z) % 3 == 0 else "packed_ice"))
    for x in range(-3, 4):
        for y in range(17, 26):
            w.set(x, y, 1, "oak_planks")
    for px in (-3, 3):
        w.set(px, 17, 2, "oak_log")
        w.set(px, 17, 3, "oak_log")
    for tx, ty, tz in [(-12, 20, 4), (-10, 27, 5), (12, 18, 4), (11, 26, 5), (-6, 29, 6), (7, 29, 6)]:
        rm.add_spruce_tree(w, tx, ty, tz, height=7)
    w.build(col, cube, mats)
    rm.add_post_lantern(col, (-2.5, 17.5, 4.30), energy=115.0)
    rm.add_post_lantern(col, (3.5, 17.5, 4.30), energy=115.0)
    rm.add_light(col, "GlacierSun", "SUN", (0, 0, 22), (0.98, 0.96, 1.0), energy=3.4, rot_deg=(58, 0, -40), use_shadow=True)
    sky_b = rm.add_light(col, "SkyBounce", "AREA", (0, 12, 16), (0.42, 0.76, 1.0), energy=380.0, radius=8.0, rot_deg=(16, 0, 0), use_shadow=False)
    if hasattr(sky_b.data, "specular_factor"):
        sky_b.data.specular_factor = 0.0

    steve = rm.build_steve_surfer(col, loc=(0.2, 6.0, 2.0), yaw_deg=0.0, banner=True, waxed=True, stance_yaw=34.0, lean_forward_deg=-14.0)
    bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=8, major_radius=0.92, minor_radius=0.032, location=(0.2, 12.0, 1.03))
    ripple = bpy.context.active_object
    ripple.data.materials.append(rm.make_emissive_mat("RippleMat", (0.78, 0.96, 1.0), strength=0.75, alpha=0.52, roughness=0.1))

    spray_root = bpy.data.objects.new("HydroSpray", None)
    col.objects.link(spray_root)
    sp_w = rm.make_emissive_mat("SprayWhiteA", (0.92, 0.98, 1.0), strength=0.55, alpha=0.86)
    sp_c = rm.make_emissive_mat("SprayCyanA", (0.30, 0.84, 1.0), strength=0.68, alpha=0.82)
    rm.add_particle_cubes(col, (-0.45, -0.7, 0.08), (-0.52, -1.0, 0.28), 22, sp_w, (0.045, 0.11), 0.40, 3.4, seed=41, lift=0.80)
    rm.add_particle_cubes(col, (0.45, -0.7, 0.08), (0.52, -1.0, 0.28), 22, sp_w, (0.045, 0.11), 0.40, 3.4, seed=42, lift=0.80)
    rm.add_particle_cubes(col, (0.0, -1.2, 0.02), (0.0, -1.0, 0.05), 22, sp_c, (0.05, 0.12), 0.62, 4.0, seed=43, lift=0.22)
    for o in list(col.objects):
        if o.name.startswith("P_"):
            o.parent = spray_root

    cam = rm.add_camera(col, loc=(-10.8, 12.2, 4.35), target=(0.8, 12.2, 1.85), lens=19.0)
    scene = bpy.context.scene

    for f in range(270, 345):
        st = (f - 270) / 74.0
        sy = 4.6 + st * 12.0
        sx = 0.2 + math.sin(st * math.pi) * 0.35
        if sy < 7.8:
            # Riding down the blue ice launch ramp!
            rz = max(1.06, (7.8 - sy) * 0.56 + 1.06)
            sz = rz
            pitch = -24.0
            ripple.hide_render = True
        else:
            # Skimming & bouncing softly across glacial water!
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
            point_camera(cam, (-8.8, sy - 0.6, 3.8), (0.6, sy + 0.8, 1.85), lens=18.0, roll_deg=-2.0)
        else:
            point_camera(cam, (-10.8, 12.2, 4.35), (0.8, 12.2, 1.85), lens=19.0, roll_deg=-2.0)

        scene.render.filepath = str(out_dir / f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def main() -> None:
    mode = parse_mode()
    if mode == "act3_trailer":
        FRAMES_TRAILER_DIR.mkdir(parents=True, exist_ok=True)
        render_act3_mineshaft_sparks(FRAMES_TRAILER_DIR, 1920, 1080, False)
        print("[act3_trailer] complete (186..269)")
        return
    if mode == "act3_shorts":
        FRAMES_SHORTS_DIR.mkdir(parents=True, exist_ok=True)
        render_act3_mineshaft_sparks(FRAMES_SHORTS_DIR, 1080, 1920, True)
        print("[act3_shorts] complete (186..269)")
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
