package dev.shieldslide.core;

import dev.shieldslide.ShieldSlide;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;

public final class ShieldSlideTags {
    public static final TagKey<Block> BRITTLE_ICE = block("brittle_ice");
    public static final TagKey<Block> ICE_SURFACES = block("ice_surfaces");
    public static final TagKey<Block> POWDER_SNOW_SURFACES = block("powder_snow_surfaces");
    public static final TagKey<Block> SNOW_SURFACES = block("snow_surfaces");
    public static final TagKey<Block> MUD_SURFACES = block("mud_surfaces");
    public static final TagKey<Block> SOFT_SURFACES = block("soft_surfaces");
    public static final TagKey<Block> HARD_SURFACES = block("hard_surfaces");
    public static final TagKey<Block> BRAKE_SURFACES = block("brake_surfaces");

    public static final TagKey<Item> SHIELDS = item("shields");
    public static final TagKey<Item> SHIELD_BLACKLIST = item("shield_blacklist");
    public static final TagKey<Item> WAX_ITEMS = item("wax_items");

    private ShieldSlideTags() {
    }

    private static TagKey<Block> block(String path) {
        return TagKey.create(Registries.BLOCK, ShieldSlide.id(path));
    }

    private static TagKey<Item> item(String path) {
        return TagKey.create(Registries.ITEM, ShieldSlide.id(path));
    }
}
