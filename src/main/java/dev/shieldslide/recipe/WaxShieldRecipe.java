package dev.shieldslide.recipe;

import com.mojang.serialization.MapCodec;
import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.ShieldDetector;
import dev.shieldslide.core.ShieldSlideTags;
import dev.shieldslide.item.ShieldSlideComponents;
import java.util.function.BiConsumer;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.CustomRecipe;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.level.Level;
//? if >=26.1 {
import net.minecraft.resources.Identifier;
//?} else {
/*import net.minecraft.core.HolderLookup;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.crafting.CraftingBookCategory;
import net.minecraft.world.item.crafting.SimpleCraftingRecipeSerializer;
*///?}

public final class WaxShieldRecipe extends CustomRecipe {
    //? if >=26.1 {
    public static final RecipeSerializer<WaxShieldRecipe> SERIALIZER = new RecipeSerializer<>(
            MapCodec.unit(WaxShieldRecipe::new),
            StreamCodec.unit(new WaxShieldRecipe())
    );

    public WaxShieldRecipe() {
        super();
    }
    //?} else {
    /*public static final RecipeSerializer<WaxShieldRecipe> SERIALIZER =
            new SimpleCraftingRecipeSerializer<>(WaxShieldRecipe::new);

    public WaxShieldRecipe(CraftingBookCategory category) {
        super(category);
    }
    *///?}

    @Override
    public boolean matches(CraftingInput input, Level level) {
        ItemStack shield = ItemStack.EMPTY;
        boolean foundWax = false;
        for (int i = 0; i < input.size(); i++) {
            ItemStack stack = input.getItem(i);
            if (stack.isEmpty()) {
                continue;
            }
            if (ShieldDetector.isValidShield(stack, ShieldSlide.config())) {
                if (!shield.isEmpty()) {
                    return false;
                }
                shield = stack;
            } else if (stack.is(ShieldSlideTags.WAX_ITEMS)) {
                if (foundWax) {
                    return false;
                }
                foundWax = true;
            } else {
                return false;
            }
        }
        return !shield.isEmpty() && foundWax;
    }

    //? if >=26.1 {
    @Override
    public ItemStack assemble(CraftingInput input) {
        return buildResult(input);
    }
    //?} else {
    /*@Override
    public ItemStack assemble(CraftingInput input, HolderLookup.Provider registries) {
        return buildResult(input);
    }

    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return width * height >= 2;
    }
    *///?}

    private static ItemStack buildResult(CraftingInput input) {
        ItemStack shield = ItemStack.EMPTY;
        for (int i = 0; i < input.size(); i++) {
            ItemStack stack = input.getItem(i);
            if (ShieldDetector.isValidShield(stack, ShieldSlide.config())) {
                shield = stack.copyWithCount(1);
                break;
            }
        }
        if (shield.isEmpty()) {
            return ItemStack.EMPTY;
        }
        int waxTicks = ShieldSlide.config().waxDurationSeconds * 20;
        ShieldSlideComponents.setWaxTicks(shield, waxTicks);
        return shield;
    }

    @Override
    public RecipeSerializer<WaxShieldRecipe> getSerializer() {
        return SERIALIZER;
    }

    //? if >=26.1 {
    public static void registerSerializer(BiConsumer<Identifier, RecipeSerializer<?>> registrar) {
        registrar.accept(ShieldSlide.id("wax_shield"), SERIALIZER);
    }
    //?} else {
    /*public static void registerSerializer(BiConsumer<ResourceLocation, RecipeSerializer<?>> registrar) {
        registrar.accept(ShieldSlide.id("wax_shield"), SERIALIZER);
    }
    *///?}
}
