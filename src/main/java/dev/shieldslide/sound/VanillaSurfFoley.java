package dev.shieldslide.sound;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.sounds.SoundEvent;
//? if >=26.1 {
import net.minecraft.resources.Identifier;
//?} else {
/*import net.minecraft.resources.ResourceLocation;
*///?}

/**
 * Resolves authentic, studio-recorded vanilla Minecraft SoundEvents directly from
 * the registry so ShieldSlide delivers organic ASMR Foley without synthetic loops.
 * Works identically across MC 1.21.1, 26.1.2, and 26.4.1 (and avoids Holder mismatches).
 */
public final class VanillaSurfFoley {
    private static SoundEvent windLoop;
    private static SoundEvent powderSnowStep;
    private static SoundEvent snowStep;
    private static SoundEvent snowBreak;
    private static SoundEvent powderSnowFall;
    private static SoundEvent glassStep;
    private static SoundEvent amethystStep;
    private static SoundEvent amethystChime;
    private static SoundEvent stoneStep;
    private static SoundEvent gravelStep;
    private static SoundEvent flintSpark;
    private static SoundEvent grindstone;
    private static SoundEvent grassStep;
    private static SoundEvent mudStep;
    private static SoundEvent waterSwim;
    private static SoundEvent waterSplash;
    private static SoundEvent boatPaddle;
    private static SoundEvent shieldBlock;
    private static SoundEvent waxOn;
    private static SoundEvent sweep;
    private static SoundEvent riptide;
    private static SoundEvent knockback;
    private static SoundEvent honeySlide;

    private VanillaSurfFoley() {
    }

    private static SoundEvent resolve(String path, SoundEvent fallback) {
        //? if >=26.1 {
        return BuiltInRegistries.SOUND_EVENT.getOptional(Identifier.withDefaultNamespace(path)).orElse(fallback);
        //?} else {
        /*return BuiltInRegistries.SOUND_EVENT.getOptional(ResourceLocation.withDefaultNamespace(path)).orElse(fallback);
        *///?}
    }

    public static SoundEvent windLoop() {
        if (windLoop == null) windLoop = resolve("item.elytra.flying", ShieldSlideSounds.WIND_RUSH);
        return windLoop;
    }

    public static SoundEvent powderSnowStep() {
        if (powderSnowStep == null) powderSnowStep = resolve("block.powder_snow.step", ShieldSlideSounds.CARVE_SNOW);
        return powderSnowStep;
    }

    public static SoundEvent snowStep() {
        if (snowStep == null) snowStep = resolve("block.snow.step", ShieldSlideSounds.CARVE_SNOW);
        return snowStep;
    }

    public static SoundEvent snowBreak() {
        if (snowBreak == null) snowBreak = resolve("block.snow.break", ShieldSlideSounds.CARVE_SNOW);
        return snowBreak;
    }

    public static SoundEvent powderSnowFall() {
        if (powderSnowFall == null) powderSnowFall = resolve("block.powder_snow.fall", ShieldSlideSounds.CARVE_SNOW);
        return powderSnowFall;
    }

    public static SoundEvent glassStep() {
        if (glassStep == null) glassStep = resolve("block.glass.step", ShieldSlideSounds.CARVE_ICE);
        return glassStep;
    }

    public static SoundEvent amethystStep() {
        if (amethystStep == null) amethystStep = resolve("block.amethyst_block.step", ShieldSlideSounds.CARVE_ICE);
        return amethystStep;
    }

    public static SoundEvent amethystChime() {
        if (amethystChime == null) amethystChime = resolve("block.amethyst_block.chime", ShieldSlideSounds.CARVE_ICE);
        return amethystChime;
    }

    public static SoundEvent stoneStep() {
        if (stoneStep == null) stoneStep = resolve("block.stone.step", ShieldSlideSounds.CARVE_STONE);
        return stoneStep;
    }

    public static SoundEvent gravelStep() {
        if (gravelStep == null) gravelStep = resolve("block.gravel.step", ShieldSlideSounds.CARVE_DIRT);
        return gravelStep;
    }

    public static SoundEvent flintSpark() {
        if (flintSpark == null) flintSpark = resolve("item.flintandsteel.use", ShieldSlideSounds.CARVE_STONE);
        return flintSpark;
    }

    public static SoundEvent grindstone() {
        if (grindstone == null) grindstone = resolve("block.grindstone.use", ShieldSlideSounds.CARVE_STONE);
        return grindstone;
    }

    public static SoundEvent grassStep() {
        if (grassStep == null) grassStep = resolve("block.grass.step", ShieldSlideSounds.CARVE_DIRT);
        return grassStep;
    }

    public static SoundEvent mudStep() {
        if (mudStep == null) mudStep = resolve("block.mud.step", ShieldSlideSounds.CARVE_DIRT);
        return mudStep;
    }

    public static SoundEvent waterSwim() {
        if (waterSwim == null) waterSwim = resolve("entity.player.swim", ShieldSlideSounds.HYDROPLANE);
        return waterSwim;
    }

    public static SoundEvent waterSplash() {
        if (waterSplash == null) waterSplash = resolve("entity.player.splash", ShieldSlideSounds.HYDROPLANE);
        return waterSplash;
    }

    public static SoundEvent boatPaddle() {
        if (boatPaddle == null) boatPaddle = resolve("entity.boat.paddle_water", ShieldSlideSounds.HYDROPLANE);
        return boatPaddle;
    }

    public static SoundEvent shieldBlock() {
        if (shieldBlock == null) shieldBlock = resolve("item.shield.block", ShieldSlideSounds.MOUNT_CLACK);
        return shieldBlock;
    }

    public static SoundEvent waxOn() {
        if (waxOn == null) waxOn = resolve("item.honeycomb.wax_on", ShieldSlideSounds.WAX_APPLY);
        return waxOn;
    }

    public static SoundEvent sweep() {
        if (sweep == null) sweep = resolve("entity.player.attack.sweep", ShieldSlideSounds.SPIN_BOOST);
        return sweep;
    }

    public static SoundEvent riptide() {
        if (riptide == null) riptide = resolve("item.trident.riptide_1", ShieldSlideSounds.SPIN_BOOST);
        return riptide;
    }

    public static SoundEvent knockback() {
        if (knockback == null) knockback = resolve("entity.player.attack.knockback", ShieldSlideSounds.MOB_BOWL);
        return knockback;
    }

    public static SoundEvent honeySlide() {
        if (honeySlide == null) honeySlide = resolve("block.honey_block.slide", ShieldSlideSounds.BRAKE_STOP);
        return honeySlide;
    }
}
