package dev.shieldslide.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;

public final class SurfLoopSoundInstance extends AbstractTickableSoundInstance {
    private boolean fadingOut = false;
    private float targetVolume = 0.0f;
    private float targetPitch = 1.0f;

    public SurfLoopSoundInstance(SoundEvent event, float initialVolume, float initialPitch) {
        super(event, SoundSource.PLAYERS, SoundInstance.createUnseededRandom());
        this.looping = true;
        this.delay = 0;
        this.relative = true;
        this.attenuation = Attenuation.NONE;
        this.x = 0.0;
        this.y = 0.0;
        this.z = 0.0;
        // Start soft and fade in smoothly so new layers never pop or click
        this.volume = Math.max(0.01f, initialVolume * 0.25f);
        this.pitch = Math.max(0.5f, Math.min(2.0f, initialPitch));
        this.targetVolume = Math.max(0.0f, initialVolume);
        this.targetPitch = Math.max(0.5f, Math.min(2.0f, initialPitch));
    }

    public void updateParams(float newVolume, float newPitch) {
        this.targetVolume = Math.max(0.0f, newVolume);
        this.targetPitch = Math.max(0.5f, Math.min(2.0f, newPitch));
    }

    public void revive() {
        this.fadingOut = false;
    }

    public void fadeOutAndStop() {
        this.fadingOut = true;
        this.targetVolume = 0.0f;
    }

    public void finish() {
        fadeOutAndStop();
    }

    @Override
    public void tick() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) {
            this.stop();
            return;
        }
        this.volume += (targetVolume - this.volume) * 0.22f;
        this.pitch += (targetPitch - this.pitch) * 0.25f;
        if (fadingOut) {
            if (this.volume <= 0.004f) {
                this.stop();
            }
        } else if (this.volume < 0.005f) {
            this.volume = 0.005f;
        }
    }
}
