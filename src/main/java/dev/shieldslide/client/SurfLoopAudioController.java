package dev.shieldslide.client;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.SurfState;
import dev.shieldslide.core.SurfaceCategory;
import dev.shieldslide.sound.VanillaSurfFoley;
import net.minecraft.client.Minecraft;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;

/**
 * Drives silky zero-cutout alpine wind rush + organic granular vanilla Minecraft
 * ASMR Foley layered dynamically by surface, speed, and left/right carve bite.
 */
public final class SurfLoopAudioController {
    private static final int AIR_GRACE_MAX_TICKS = 6;
    private static final int CARVE_SWISH_COOLDOWN_TICKS = 10;

    private static SurfLoopSoundInstance windLoop = null;
    private static SurfaceCategory lastGroundSurface = SurfaceCategory.AIR;
    private static int airGraceTicks = 0;
    private static float glideAccum = 0.0f;
    private static int grainCount = 0;
    private static int carveSwishCooldown = 0;
    private static int prevCarveSign = 0;

    private SurfLoopAudioController() {
    }

    public static void update(Minecraft mc, ClientSurfTracker.SurfSnapshot snap) {
        if (mc.player == null || mc.level == null || snap == null || !snap.isActive()) {
            stopAll();
            return;
        }
        float cfgVol = ShieldSlide.config().soundVolume;
        if (cfgVol <= 0.001f) {
            stopAll();
            return;
        }
        if (carveSwishCooldown > 0) {
            carveSwishCooldown--;
        }

        float normSpeed = Math.max(0.0f, Math.min(1.0f, snap.smoothSpeed / 1.35f));
        float carveAmt = snap.carveIntensity();
        boolean airborneState = snap.state == SurfState.AIRBORNE_SURF;
        RandomSource rng = mc.level.getRandom();

        // Layer 1: Continuous silky alpine wind rush (real Mojang Elytra recording!)
        if (windLoop != null && windLoop.isStopped()) {
            windLoop = null;
        }
        if (snap.smoothSpeed >= 0.24f) {
            float windNorm = Math.max(0.0f, Math.min(1.0f, (snap.smoothSpeed - 0.24f) / 1.15f));
            float airSwell = airborneState ? 1.28f : 1.0f;
            float windVol = (0.14f + 0.56f * windNorm) * airSwell * cfgVol;
            float windPitch = 0.80f + 0.44f * windNorm + (airborneState ? 0.08f : 0.0f);
            if (windLoop == null) {
                windLoop = new SurfLoopSoundInstance(VanillaSurfFoley.windLoop(), windVol, windPitch);
                mc.getSoundManager().play(windLoop);
            } else {
                windLoop.revive();
                windLoop.updateParams(windVol, windPitch);
            }
        } else if (windLoop != null) {
            windLoop.fadeOutAndStop();
        }

        // Air-gap hysteresis so micro-hops over stairs/slopes never drop surface Foley
        SurfaceCategory effectiveSurface;
        boolean inGraceAir = false;
        if (snap.surface != SurfaceCategory.AIR && snap.surface != SurfaceCategory.BRAKE) {
            airGraceTicks = 0;
            lastGroundSurface = snap.surface;
            effectiveSurface = snap.surface;
        } else {
            airGraceTicks++;
            if (airGraceTicks <= AIR_GRACE_MAX_TICKS
                    && lastGroundSurface != SurfaceCategory.AIR
                    && lastGroundSurface != SurfaceCategory.BRAKE) {
                effectiveSurface = lastGroundSurface;
                inGraceAir = true;
            } else {
                effectiveSurface = SurfaceCategory.AIR;
            }
        }

        // Layer 2: Speed-locked organic vanilla Minecraft granular ASMR Foley
        if (effectiveSurface != SurfaceCategory.AIR && snap.smoothSpeed >= 0.14f) {
            glideAccum += 0.24f + normSpeed * 0.58f + carveAmt * 0.22f;
            if (glideAccum >= 1.0f) {
                glideAccum = Math.min(glideAccum - 1.0f, 0.35f);
                grainCount++;
                float airGain = inGraceAir ? 0.55f : 1.0f;
                playSurfaceGrain(mc, rng, effectiveSurface, normSpeed, carveAmt, airGain * cfgVol);
            }
        } else {
            glideAccum = 0.0f;
        }

        // Layer 3: Crisp carve-reversal edge bite when slicing left <-> right
        int carveSign = snap.signedCarve() > 0.28f ? 1 : (snap.signedCarve() < -0.28f ? -1 : 0);
        if (effectiveSurface != SurfaceCategory.AIR
                && !inGraceAir
                && carveSign != 0
                && carveSign != prevCarveSign
                && carveSwishCooldown <= 0
                && snap.smoothSpeed >= 0.30f) {
            carveSwishCooldown = CARVE_SWISH_COOLDOWN_TICKS;
            playCarveBite(mc, rng, effectiveSurface, normSpeed, cfgVol);
        }
        prevCarveSign = carveSign;
    }

    private static void playSurfaceGrain(
            Minecraft mc,
            RandomSource rng,
            SurfaceCategory surface,
            float normSpeed,
            float carveAmt,
            float gainScale
    ) {
        double x = mc.player.getX();
        double y = mc.player.getY() + 0.05;
        double z = mc.player.getZ();

        switch (surface) {
            case SNOW -> {
                play(mc, x, y, z, VanillaSurfFoley.powderSnowStep(),
                        (0.42f + 0.30f * normSpeed) * gainScale,
                        randRange(rng, 0.90f, 1.18f) + normSpeed * 0.10f);
                play(mc, x, y, z, VanillaSurfFoley.snowStep(),
                        (0.24f + 0.20f * normSpeed) * gainScale,
                        randRange(rng, 1.18f, 1.42f));
                if (carveAmt > 0.35f) {
                    play(mc, x, y, z, VanillaSurfFoley.snowBreak(),
                            (0.22f + 0.16f * Math.min(1.0f, carveAmt)) * gainScale,
                            randRange(rng, 1.32f, 1.58f));
                }
            }
            case ICE, BRITTLE_ICE -> {
                play(mc, x, y, z, VanillaSurfFoley.powderSnowStep(),
                        (0.36f + 0.22f * normSpeed) * gainScale,
                        randRange(rng, 1.55f, 1.85f));
                play(mc, x, y, z, VanillaSurfFoley.glassStep(),
                        (0.14f + 0.12f * normSpeed) * gainScale,
                        randRange(rng, 1.62f, 1.98f));
                if ((grainCount & 1) == 0) {
                    play(mc, x, y, z, VanillaSurfFoley.amethystStep(),
                            (0.14f + 0.10f * normSpeed) * gainScale,
                            randRange(rng, 1.55f, 1.92f));
                }
                if (surface == SurfaceCategory.BRITTLE_ICE && rng.nextInt(5) == 0) {
                    play(mc, x, y, z, VanillaSurfFoley.amethystChime(),
                            0.12f * gainScale,
                            randRange(rng, 1.30f, 1.75f));
                }
            }
            case HARD -> {
                play(mc, x, y, z, VanillaSurfFoley.stoneStep(),
                        (0.34f + 0.21f * normSpeed) * gainScale,
                        randRange(rng, 1.22f, 1.52f));
                play(mc, x, y, z, VanillaSurfFoley.gravelStep(),
                        (0.22f + 0.14f * normSpeed) * gainScale,
                        randRange(rng, 1.35f, 1.65f));
                if (normSpeed > 0.25f && (grainCount % 2 == 0 || rng.nextInt(3) == 0)) {
                    play(mc, x, y, z, VanillaSurfFoley.flintSpark(),
                            (0.18f + 0.10f * normSpeed) * gainScale,
                            randRange(rng, 1.35f, 1.80f));
                }
                if (carveAmt > 0.45f) {
                    play(mc, x, y, z, VanillaSurfFoley.grindstone(),
                            0.16f * gainScale,
                            randRange(rng, 1.30f, 1.55f));
                }
            }
            case MUD_WET -> {
                play(mc, x, y, z, VanillaSurfFoley.mudStep(),
                        (0.38f + 0.22f * normSpeed) * gainScale,
                        randRange(rng, 1.02f, 1.28f));
                play(mc, x, y, z, VanillaSurfFoley.gravelStep(),
                        (0.20f + 0.12f * normSpeed) * gainScale,
                        randRange(rng, 1.12f, 1.38f));
            }
            case SOFT -> {
                play(mc, x, y, z, VanillaSurfFoley.grassStep(),
                        (0.38f + 0.22f * normSpeed) * gainScale,
                        randRange(rng, 1.05f, 1.32f));
                play(mc, x, y, z, VanillaSurfFoley.gravelStep(),
                        (0.18f + 0.12f * normSpeed) * gainScale,
                        randRange(rng, 1.10f, 1.38f));
            }
            case WATER -> {
                play(mc, x, y, z, VanillaSurfFoley.waterSwim(),
                        (0.40f + 0.25f * normSpeed) * gainScale,
                        randRange(rng, 1.15f, 1.42f));
                play(mc, x, y, z, VanillaSurfFoley.boatPaddle(),
                        (0.30f + 0.18f * normSpeed) * gainScale,
                        randRange(rng, 1.25f, 1.55f));
                if (carveAmt > 0.35f) {
                    play(mc, x, y, z, VanillaSurfFoley.waterSplash(),
                            0.22f * gainScale,
                            randRange(rng, 1.22f, 1.48f));
                }
            }
            default -> {
            }
        }
    }

    private static void playCarveBite(
            Minecraft mc,
            RandomSource rng,
            SurfaceCategory surface,
            float normSpeed,
            float cfgVol
    ) {
        double x = mc.player.getX();
        double y = mc.player.getY() + 0.08;
        double z = mc.player.getZ();
        switch (surface) {
            case SNOW -> play(mc, x, y, z, VanillaSurfFoley.snowBreak(),
                    (0.34f + 0.18f * normSpeed) * cfgVol,
                    randRange(rng, 1.22f, 1.48f));
            case ICE, BRITTLE_ICE -> {
                play(mc, x, y, z, VanillaSurfFoley.glassStep(),
                        (0.28f + 0.14f * normSpeed) * cfgVol,
                        randRange(rng, 1.58f, 1.88f));
                play(mc, x, y, z, VanillaSurfFoley.amethystStep(),
                        0.22f * cfgVol,
                        randRange(rng, 1.60f, 1.95f));
            }
            case HARD -> play(mc, x, y, z, VanillaSurfFoley.grindstone(),
                    (0.26f + 0.12f * normSpeed) * cfgVol,
                    randRange(rng, 1.28f, 1.58f));
            case WATER -> play(mc, x, y, z, VanillaSurfFoley.waterSplash(),
                    (0.32f + 0.16f * normSpeed) * cfgVol,
                    randRange(rng, 1.18f, 1.45f));
            default -> play(mc, x, y, z, VanillaSurfFoley.gravelStep(),
                    (0.28f + 0.12f * normSpeed) * cfgVol,
                    randRange(rng, 1.15f, 1.38f));
        }
    }

    private static void play(Minecraft mc, double x, double y, double z, SoundEvent event, float vol, float pitch) {
        if (event == null || vol <= 0.005f) {
            return;
        }
        mc.level.playLocalSound(x, y, z, event, SoundSource.PLAYERS, Math.min(1.0f, vol), pitch, false);
    }

    private static float randRange(RandomSource rng, float min, float max) {
        return min + rng.nextFloat() * (max - min);
    }

    public static void stopAll() {
        if (windLoop != null) {
            windLoop.fadeOutAndStop();
        }
        lastGroundSurface = SurfaceCategory.AIR;
        airGraceTicks = 0;
        glideAccum = 0.0f;
        grainCount = 0;
        carveSwishCooldown = 0;
        prevCarveSign = 0;
    }
}
