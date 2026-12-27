package dev.shieldslide.item;

import com.mojang.serialization.Codec;
import dev.shieldslide.ShieldSlide;
import java.util.function.BiConsumer;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.world.item.ItemStack;
//? if >=26.1 {
import net.minecraft.resources.Identifier;
//?} else {
/*import net.minecraft.resources.ResourceLocation;
*///?}

public final class ShieldSlideComponents {
    public static final DataComponentType<Integer> WAX_TICKS = DataComponentType.<Integer>builder()
            .persistent(Codec.INT)
            .networkSynchronized(ByteBufCodecs.VAR_INT)
            .build();

    private ShieldSlideComponents() {
    }

    public static int getWaxTicks(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return 0;
        }
        Integer ticks = stack.get(WAX_TICKS);
        return ticks != null && ticks > 0 ? ticks : 0;
    }

    public static boolean isWaxed(ItemStack stack) {
        return getWaxTicks(stack) > 0;
    }

    public static void setWaxTicks(ItemStack stack, int ticks) {
        if (stack == null || stack.isEmpty()) {
            return;
        }
        if (ticks <= 0) {
            stack.remove(WAX_TICKS);
        } else {
            stack.set(WAX_TICKS, ticks);
        }
    }

    //? if >=26.1 {
    public static void registerAll(BiConsumer<Identifier, DataComponentType<?>> registrar) {
        registrar.accept(ShieldSlide.id("wax_ticks"), WAX_TICKS);
    }
    //?} else {
    /*public static void registerAll(BiConsumer<ResourceLocation, DataComponentType<?>> registrar) {
        registrar.accept(ShieldSlide.id("wax_ticks"), WAX_TICKS);
    }
    *///?}
}
