# Changelog

## [0.1.0] - 2026-12-27

Initial public release of **ShieldSlide** across **Minecraft 1.21.1, 26.1.2, and 26.4.1 (Deep Freeze)** on both **Fabric** and **NeoForge**.

### Highlights

- **Physics-Based Shield Surfing (Zero New Items):** Hold any vanilla or modded shield (`#minecraft:shields`, `#c:tools/shield`, `ShieldItem`, or whitelist) and press **Shift + Right-Click mid-air** (or bind an optional hotkey) to flip the shield beneath your feet.
- **Tag-Driven Surface Matrix:** Dynamic friction, speed caps, durability wear, particles, and sounds across Ice, **26.4 Brittle Ice**, Snow / Powder Snow, Wet/Mud slopes, Dirt/Sand/Stairs/Slabs, Stone/Calcite/Metal, Water hydroplaning, and instant-brake blocks (Soul Sand, Honey, Cobweb, Slime).
- **26.4 Deep Freeze Showcase:** Surfing over **Brittle Ice** cracks and shatters blocks behind you after a 0.35s cinematic delay; surfing over **Powder Snow** glides cleanly across the top without sinking or freezing.
- **Water Hydroplaning:** Enter water at high speed (`>= 0.65 b/t`) to skim across source or flowing water surfaces.
- **Honeycomb Waxing:** Craft any shield with 1 **Honeycomb** to apply a `shieldslide:wax_ticks` data component (60s active surf, -20% friction, -50% wear, golden wax tooltip & shimmer particles, preserving banner patterns, enchantments, and durability).
- **Skill Ceiling Moves:**
  - **Slope Cushion:** Landing on slopes converts vertical energy into horizontal speed and reduces fall damage by up to 50% (15% on flat ground).
  - **360° Spin-Boost:** Left-Click while surfing to spin with a wind ring, refresh speed, and knock back nearby mobs (2.5s cooldown).
  - **Ramp Jump:** Press `Space` at slope edges to keep 100% horizontal speed with +20% jump height.
  - **Mob Bowling:** High-speed collisions slam mobs sideways for 2–4 hearts of kinetic damage.
- **Zero Mixins & Zero Custom Shaders:** Pure Fabric/NeoForge APIs and vanilla render layers for 100% **26.4 Vulkan, Sodium, and Iris** compatibility. Includes 3rd-person horizontal shield layer preserving banner patterns and enchantment glint, minimal 1st-person HUD, and native NeoForge camera roll (`±6°`), dynamic FOV, and lowered hand rumble.
- **Server-Authoritative & Configurable:** Anti-cheat speed cap (`1.45 b/t`), cooldowns, server-side wear/damage/brittle-ice scheduling, and full `config/shieldslide.json`.
- **Audio & Localization:** 12 custom mono 44.1 kHz Vorbis Foley sound effects with 3-layer speed-scaled playback, plus complete translations in **10 languages** (`en_us`, `tr_tr`, `de_de`, `es_es`, `fr_fr`, `pt_br`, `ru_ru`, `zh_cn`, `ja_jp`, `ko_kr`).
