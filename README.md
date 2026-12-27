<p align="center">
  <img src="src/main/resources/assets/shieldslide/icon.png" width="128" height="128" alt="ShieldSlide icon" />
</p>

<h1 align="center">ShieldSlide</h1>

<p align="center">
  <strong>Vanilla+ physics-based shield surfing for Minecraft — zero new items, zero custom shaders, 26.4 Deep Freeze ready.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Minecraft-1.21.1%20%7C%2026.1.2%20%7C%2026.4.1-38bdf8?style=for-the-badge" alt="Minecraft versions" />
  <img src="https://img.shields.io/badge/Loaders-Fabric%20%26%20NeoForge-f59e0b?style=for-the-badge" alt="Loaders" />
  <img src="https://img.shields.io/badge/Vulkan%20Safe-Zero%20Shaders-22c55e?style=for-the-badge" alt="26.4 Vulkan Safe" />
  <img src="https://img.shields.io/badge/License-MIT-94a3b8?style=for-the-badge" alt="MIT License" />
</p>

---

## Preview

| 26.4 Deep Freeze Brittle Ice | Frozen Peak Powder Snow |
| :---: | :---: |
| ![Brittle Ice carving loop](media/gifs/shieldslide_brittle_ice.webp) | ![Powder snow glide loop](media/gifs/shieldslide_powder_snow.webp) |
| **360° Spin & Mob Bowling** | **Glacial Lake Hydroplane** |
| ![Mineshaft sparks and spin bowling](media/gifs/shieldslide_sparks_bowling.webp) | ![Glacial lake hydroplane loop](media/gifs/shieldslide_hydroplane.webp) |

---

## Screenshots & Guide

![Deep Freeze Brittle Ice Cave](media/screenshots/01_deep_freeze_brittle_ice.png)

![Frozen Peak Powder Snow POV](media/screenshots/02_frozen_peak_powder_snow.png)

![Mineshaft Sparks & Mob Bowling](media/screenshots/03_stone_mineshaft_sparks_bowling.png)

![Glacial Lake Hydroplane](media/screenshots/04_glacial_lake_hydroplane.png)

![How It Works Guide](media/screenshots/05_how_it_works_guide.png)

---

## Highlights

- **Zero New Items:** Uses any vanilla or modded shield (`ShieldItem`, `#minecraft:shields`, `#c:tools/shield`, or config whitelist).
- **26.4 Deep Freeze Showcase:** Carve across **Brittle Ice** bridges that crack and shatter behind you after 0.35s, and skim over **Powder Snow** without sinking or freezing.
- **Honeycomb Waxing:** Craft any shield with 1 **Honeycomb** for 60s of active surfing (**-20% friction**, **-50% durability wear**, golden wax tooltip & shimmer). Preserves banner patterns, enchantments, and durability!
- **Skill Moves:** Slope Cushion (up to **50% fall damage reduction** + horizontal speed boost), **360° Spin-Boost** (Left-Click), **Ramp Jump** (`Space` keeping 100% horizontal speed + 20% height), and **Mob Bowling** (2–4 hearts kinetic knockback).
- **Water Hydroplaning:** Hit source or flowing water at `0.65+ b/t` to skim across the surface.
- **Vulkan & Shader Safe:** 4 lightweight client-only animation Mixins, zero server Mixins, and zero custom shaders — 100% **26.4 Vulkan**, Sodium, and Iris compatible.
- **10 Languages & Authentic Vanilla ASMR Foley:** Speed- and carve-reactive vanilla Minecraft Foley layering + 12 bundled `.ogg` fallback effects + `en_us`, `tr_tr`, `de_de`, `es_es`, `fr_fr`, `pt_br`, `ru_ru`, `zh_cn`, `ja_jp`, `ko_kr`.
- **Alpine Test Course:** Run `/shieldslide track` (Singleplayer or Creative) to spawn a 228-block snow, Brittle Ice cave, stone stair, 6-skeleton bowling, and glacial lake hydroplane course.

---

## Building from Source

Requires **Temurin JDK 25** (for Stonecutter `0.10.1` and MC `26.x`) and **JDK 21** toolchain (auto-detected for `1.21.1`).

```powershell
$env:JAVA_HOME = "C:\path\to\jdk-25"
.\gradlew.bat chiseledBuild --no-daemon
```

All 6 release JARs are collected into `build/libs/`:

- `shieldslide-0.1.1+1.21.1-fabric.jar`
- `shieldslide-0.1.1+1.21.1-neoforge.jar`
- `shieldslide-0.1.1+26.1.2-fabric.jar`
- `shieldslide-0.1.1+26.1.2-neoforge.jar`
- `shieldslide-0.1.1+26.4.1-fabric.jar`
- `shieldslide-0.1.1+26.4.1-neoforge.jar`

Run unit tests and the JAR integrity audit:

```powershell
.\gradlew.bat :1.21.1-fabric:test :26.1.2-fabric:test :26.4.1-fabric:test --no-daemon
python scripts/audit_jars.py
```

---

## Configuration (`config/shieldslide.json`)

Auto-created on first launch with safe clamping:

- `maxSpeedBlocksPerTick` (`1.45`)
- `durabilityWearMultiplier` (`1.0`)
- `waxDurationSeconds` (`60`), `waxFrictionMultiplier` (`0.80`), `waxWearMultiplier` (`0.50`)
- `slopeFallReduction` (`0.50`), `flatFallReduction` (`0.15`)
- `enableBrittleIceCrack` (`true`), `brittleIceBreakDelayTicks` (`7`)
- `enableHydroplaning` (`true`), `enableSpinBoost` (`true`), `enableMobBowling` (`true`)
- `enableCameraRoll` (`true`), `enableDynamicFov` (`true`), `showHud` (`true`), `useMinimalFirstPersonOverlay` (`false`)
- `shieldWhitelist` / `shieldBlacklist` (`[]`)

---

## License

Licensed under the [MIT License](LICENSE).
