package dev.shieldslide.core;

import dev.shieldslide.config.ShieldSlideConfig;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShieldItem;

public final class ShieldDetector {
    private ShieldDetector() {
    }

    public static boolean isValidShield(ItemStack stack, ShieldSlideConfig cfg) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        String itemId = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
        if (stack.is(ShieldSlideTags.SHIELD_BLACKLIST) || cfg.shieldBlacklist.contains(itemId)) {
            return false;
        }
        if (stack.getItem() instanceof ShieldItem) {
            return true;
        }
        if (stack.is(ShieldSlideTags.SHIELDS)) {
            return true;
        }
        return cfg.shieldWhitelist.contains(itemId);
    }

    public static InteractionHand findShieldHand(Player player, ShieldSlideConfig cfg) {
        if (player == null) {
            return null;
        }
        if (player.isUsingItem() && isValidShield(player.getUseItem(), cfg)) {
            return player.getUsedItemHand();
        }
        if (isValidShield(player.getMainHandItem(), cfg)) {
            return InteractionHand.MAIN_HAND;
        }
        if (isValidShield(player.getOffhandItem(), cfg)) {
            return InteractionHand.OFF_HAND;
        }
        return null;
    }
}
