# ShieldSlide

**Flip any vanilla or modded shield beneath your feet and carve down snowy peaks, 26.4 Ice Caves, stairs, and glacial lakes — with zero new items and zero custom shaders (26.4 Vulkan safe).**

Inspired by *Zelda: Breath of the Wild*, **ShieldSlide** transforms the shield you already craft on day one into a tactile, physics-driven movement tool. No clunky sled items, no enchantments locked behind late-game tables, no worldgen bloat.

---

## Key Features

- **Instant Trigger:** Hold any shield (main hand or offhand) and press **Shift + Right-Click mid-air** — or bind an optional dedicated hotkey in Controls.
- **26.4 Deep Freeze Ready:** Carve across underground **Brittle Ice** bridges that crack and shatter **0.35s behind you**, and glide straight over **Powder Snow** without sinking or freezing.
- **Water Hydroplaning:** Hit any lake or river at high speed (`0.65+ b/t`) to skim across source or flowing water surfaces.
- **Honeycomb Waxing (Zero New Items):** Combine any shield with **1 Honeycomb** in a crafting grid to wax it for **60 seconds** of active surfing (**-20% friction**, **-50% durability wear**, golden tooltip timer & shimmer particles). Keeps banners, enchantments, and durability intact!
- **Full Skill Ceiling:**
  - **Slope Cushion:** Land on slopes or stairs to reduce fall damage by up to **50%** and convert the drop into forward speed (**15%** on flat ground).
  - **360° Spin-Boost:** Press **Left-Click** while surfing to spin with a wind ring, refresh momentum, and knock back nearby mobs (2.5s cooldown).
  - **Ramp Jump:** Press **Space** on slopes to preserve 100% horizontal speed with +20% jump height.
  - **Mob Bowling:** Slam into enemies at high speed for **2–4 hearts** of kinetic knockback!
- **120 FPS Snowboarder Animations:** Full-size horizontal shield beneath your boots (`1.95×` scale, banner & enchant glint preserved), zero duplicate hand shield, smooth carving bank, speed tuck, landing knee compression, and eased 360° Spin-Boost.
- **Authentic Vanilla ASMR Foley Audio:** Zero-cutout continuous alpine wind rush + speed- and carve-driven vanilla Minecraft surface Foley (`powder_snow`, `snow.break`, `glass`, `amethyst`, `flintandsteel`, `grindstone`, `swim`, `shield.block`, `riptide`) plus surface-reactive particles.
- **Banner & Modded Shield Support:** Works with any `ShieldItem`, `#minecraft:shields`, `#c:tools/shield`, or custom whitelist IDs. Your banner pattern and enchantment glint render right under your boots!

---

## Surface Physics Matrix

| Surface Category | Friction | Max Speed | Shield Wear | Special Behavior |
| --- | --- | --- | --- | --- |
| **Ice / Packed / Blue / 26.4 Brittle Ice** | Very Low (`0.015`) | `1.85×` | **None** | Frost spray; **Brittle Ice cracks & shatters behind you** |
| **Snow / Powder Snow** | Low (`0.035`) | `1.55×` | **None** | White rooster-tail; **skims Powder Snow without sinking** |
| **Mud / Wet Slopes (Rain)** | Low (`0.045`) | `1.45×` | Very Low | Rain makes slopes & stone **25% slipperier** |
| **Grass / Dirt / Sand / Stairs / Slabs** | Medium (`0.075`) | `1.25×` | Low | Smooth automatic step-down on stairs & slopes |
| **Stone / Deepslate / Calcite / Metal** | High (`0.130`) | `1.05×` | Medium | **Orange spark showers** & sharp metal scrape audio |
| **Water (Hydroplane)** | Dynamic | Entry Speed | **None** | Skim 5–9 blocks across source or flowing water |
| **Soul Sand / Honey / Cobweb / Slime** | Brake Lock | `0.20×` | **None** | Instant lock & comedic forward hop |

---

## Controls

| Action | Default Input |
| --- | --- |
| Start Surfing | **Mid-Air + Shift + Right-Click** (or optional hotkey) |
| Carve / Steer | **A / D** & Mouse Look |
| Ramp Jump | **Space** (on ground / slope edge) |
| 360° Spin-Boost | **Left-Click** (2.5s cooldown) |
| Stop Surfing | **Shift** (or slow down / hit a brake surface) |

---

## Technical Safety & Compatibility

- **4 Lightweight Client-Only Animation Mixins, Zero Server Mixins & Zero Custom Shaders** — fully compatible with **Minecraft 26.4 Vulkan**, **Sodium**, **Iris**, and shaderpacks.
- **Server-Authoritative & Anti-Cheat Safe:** Hard speed cap (`1.45 b/t`), trigger cooldowns, server-side durability wear, brittle-ice cracking, fall-damage reduction, and mob bowling.
- **Full Configuration:** Tune speed caps, wear multipliers, wax duration, camera roll, dynamic FOV, minimal HUD, particle/sound toggles, and shield whitelist/blacklist in `config/shieldslide.json`.
- **10 Languages Included:** English, Turkish, German, Spanish, French, Portuguese (BR), Russian, Chinese (Simplified), Japanese, and Korean.
- **Built-In Alpine Test Course:** Run `/shieldslide track` (Singleplayer or Creative) to spawn a 228-block snow chute, 26.4 Brittle Ice cave, stone stairways, 6-skeleton bowling arena, and glacial lake hydroplane course.

---

## Supported Versions

- **Minecraft 26.4.1** (Deep Freeze) — Fabric & NeoForge
- **Minecraft 26.1.2** — Fabric & NeoForge
- **Minecraft 1.21.1** — Fabric & NeoForge

*Fabric builds require **Fabric API**.*
