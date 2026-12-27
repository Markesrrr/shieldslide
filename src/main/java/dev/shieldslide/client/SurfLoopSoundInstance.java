package dev.shieldslide.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;

public final class SurfLoopSoundInstance extends AbstractTickableSoundInstance {
    private boolean finished = false;
    private float targetVolume = 0.0f;
    private float targetPitch = 1.0f;

    public SurfLoopSoundInstance(SoundEvent event, float initialVolume, float initialPitch) {
        super(event, SoundSource.PLAYERS, SoundInstance.createUnseededRandom());
        this.looping = true;
        this.delay = 0;
        this.relative = true;
        this.x = 0.0;
        this.y = 0.0;
        this.z = 0.0;
        this.volume = Math.max(0.001f, initialVolume);
        this.pitch = initialPitch;
        this.targetVolume = initialVolume;
        this.targetPitch = initialPitch;
    }

    public void updateParams(float newVolume, float newPitch) {
        this.targetVolume = Math.max(0.0f, newVolume);
        this.targetPitch = Math.max(0.5f, Math.min(2.0f, newPitch));
    }

    public void finish() {
        this.finished = true;
        this.stop();
    }

    @Override
    public void tick() {
        Minecraft mc = Minecraft.getInstance();
        if (finished || mc.player == null || mc.level == null) {
            this.stop();
            return;
        }
        this.volume += (targetVolume - this.volume) * 0.35f;
        this.pitch += (targetPitch - this.pitch) * 0.35f;
        if (this.volume < 0.005f) {
            this.volume = 0.005f;
        }
    }
}
