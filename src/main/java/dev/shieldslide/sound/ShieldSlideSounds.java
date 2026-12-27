package dev.shieldslide.sound;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.SurfaceCategory;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.BiConsumer;
import net.minecraft.sounds.SoundEvent;
//? if >=26.1 {
import net.minecraft.resources.Identifier;
//?} else {
/*import net.minecraft.resources.ResourceLocation;
*///?}

public final class ShieldSlideSounds {
    private static final Map<String, SoundEvent> ALL = new LinkedHashMap<>();

    public static final SoundEvent MOUNT_CLACK = create("mount_clack");
    public static final SoundEvent DISMOUNT = create("dismount");
    public static final SoundEvent CARVE_ICE = create("carve_ice");
    public static final SoundEvent CARVE_SNOW = create("carve_snow");
    public static final SoundEvent CARVE_DIRT = create("carve_dirt");
    public static final SoundEvent CARVE_STONE = create("carve_stone");
    public static final SoundEvent HYDROPLANE = create("hydroplane");
    public static final SoundEvent WIND_RUSH = create("wind_rush");
    public static final SoundEvent SPIN_BOOST = create("spin_boost");
    public static final SoundEvent MOB_BOWL = create("mob_bowl");
    public static final SoundEvent BRAKE_STOP = create("brake_stop");
    public static final SoundEvent WAX_APPLY = create("wax_apply");

    private ShieldSlideSounds() {
    }

    private static SoundEvent create(String path) {
        SoundEvent event = SoundEvent.createVariableRangeEvent(ShieldSlide.id(path));
        ALL.put(path, event);
        return event;
    }

    public static SoundEvent loopForSurface(SurfaceCategory category) {
        return switch (category) {
            case ICE, BRITTLE_ICE -> CARVE_ICE;
            case SNOW -> CARVE_SNOW;
            case MUD_WET, SOFT -> CARVE_DIRT;
            case HARD -> CARVE_STONE;
            case WATER -> HYDROPLANE;
            case BRAKE, AIR -> null;
        };
    }

    //? if >=26.1 {
    public static void registerAll(BiConsumer<Identifier, SoundEvent> registrar) {
        ALL.forEach((path, event) -> registrar.accept(ShieldSlide.id(path), event));
    }
    //?} else {
    /*public static void registerAll(BiConsumer<ResourceLocation, SoundEvent> registrar) {
        ALL.forEach((path, event) -> registrar.accept(ShieldSlide.id(path), event));
    }
    *///?}
}
