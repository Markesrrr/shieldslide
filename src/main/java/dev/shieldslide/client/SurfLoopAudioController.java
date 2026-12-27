package dev.shieldslide.client;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.SurfaceCategory;
import dev.shieldslide.sound.ShieldSlideSounds;
import net.minecraft.client.Minecraft;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;

public final class SurfLoopAudioController {
    private static SurfLoopSoundInstance surfaceLoop;
    private static SurfaceCategory activeSurface;
    private static SurfLoopSoundInstance windLoop;
    private static int crackleTimer = 0;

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
        float normSpeed = Math.max(0.0f, Math.min(1.0f, snap.smoothSpeed / 1.35f));

        // Layer 1: Surface carving loop
        SoundEvent desired = ShieldSlideSounds.loopForSurface(snap.surface);
        if (desired == null) {
            stopSurfaceLoop();
        } else {
            if (surfaceLoop == null || surfaceLoop.isStopped() || activeSurface != snap.surface) {
                stopSurfaceLoop();
                float vol = (0.18f + 0.62f * normSpeed) * cfgVol;
                float pitch = 0.78f + 0.65f * normSpeed;
                surfaceLoop = new SurfLoopSoundInstance(desired, vol, pitch);
                activeSurface = snap.surface;
                mc.getSoundManager().play(surfaceLoop);
            } else {
                float vol = (0.18f + 0.62f * normSpeed) * cfgVol;
                float pitch = 0.78f + 0.65f * normSpeed;
                surfaceLoop.updateParams(vol, pitch);
            }
        }

        // Layer 2: Wind rush loop above 0.72 b/t
        if (snap.smoothSpeed >= 0.72f) {
            float windNorm = Math.max(0.0f, Math.min(1.0f, (snap.smoothSpeed - 0.72f) / 0.73f));
            float windVol = (0.12f + 0.52f * windNorm) * cfgVol;
            float windPitch = 0.90f + 0.35f * windNorm;
            if (windLoop == null || windLoop.isStopped()) {
                windLoop = new SurfLoopSoundInstance(ShieldSlideSounds.WIND_RUSH, windVol, windPitch);
                mc.getSoundManager().play(windLoop);
            } else {
                windLoop.updateParams(windVol, windPitch);
            }
        } else {
            stopWindLoop();
        }

        // Layer 3: Spark crackle bursts on hard surfaces
        if (snap.surface == SurfaceCategory.HARD && snap.smoothSpeed >= 0.35f) {
            crackleTimer++;
            if (crackleTimer >= 6) {
                crackleTimer = 0;
                mc.level.playLocalSound(
                        mc.player.getX(),
                        mc.player.getY() + 0.1,
                        mc.player.getZ(),
                        ShieldSlideSounds.CARVE_STONE,
                        SoundSource.PLAYERS,
                        (0.22f + 0.25f * normSpeed) * cfgVol,
                        1.45f + 0.25f * normSpeed,
                        false
                );
            }
        } else {
            crackleTimer = 0;
        }
    }

    public static void stopAll() {
        stopSurfaceLoop();
        stopWindLoop();
        crackleTimer = 0;
    }

    private static void stopSurfaceLoop() {
        if (surfaceLoop != null) {
            surfaceLoop.finish();
            surfaceLoop = null;
        }
        activeSurface = null;
    }

    private static void stopWindLoop() {
        if (windLoop != null) {
            windLoop.finish();
            windLoop = null;
        }
    }
}
