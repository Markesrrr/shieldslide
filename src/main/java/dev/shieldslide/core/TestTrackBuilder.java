package dev.shieldslide.core;

import com.mojang.brigadier.CommandDispatcher;
import dev.shieldslide.item.ShieldSlideComponents;
import java.util.Collections;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
//? if >=26.1 {
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.monster.skeleton.Skeleton;
//?} else {
/*import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.monster.Skeleton;
*///?}

/**
 * Generates a 228-block epic alpine sledding test course (/shieldslide track):
 *  - Summit Launch Deck
 *  - Giant Frozen Peak S-curve Snow & Powder Snow chute (46-block vertical drop!)
 *  - 26.4 Deep Freeze Ice Cave with Brittle Ice bridge (falls back to Blue Ice on <26.4)
 *  - Sparking Cobblestone/Stone Stairway & 6-Skeleton Mob Bowling Arena
 *  - Blue-Ice Mega Jump -> Glacial Lake Hydroplane -> Lantern-lit Oak Pier Finish
 */
public final class TestTrackBuilder {
    private TestTrackBuilder() {
    }

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(
                Commands.literal("shieldslide")
                        .then(Commands.literal("track").executes(ctx -> {
                            ServerPlayer player = ctx.getSource().getPlayerOrException();
                            if (!ctx.getSource().getServer().isSingleplayer() && !player.isCreative()) {
                                player.sendSystemMessage(Component.literal("[ShieldSlide] Creative mode is required in multiplayer to build the test track.")
                                        .withStyle(ChatFormatting.RED));
                                return 0;
                            }
                            buildAndTeleport(player);
                            return 1;
                        }))
        );
    }

    public static void buildAndTeleport(ServerPlayer player) {
        ServerLevel level = getServerLevel(player);
        int ox = player.getBlockX();
        int oz = player.getBlockZ() + 8;
        int topY = Math.min(230, Math.max(145, player.getBlockY() + 72));
        Block brittleIce = resolveBrittleIce();
        BlockState stairNorth = Blocks.STONE_STAIRS.defaultBlockState().setValue(StairBlock.FACING, Direction.NORTH);
        BlockState hangingLantern = Blocks.LANTERN.defaultBlockState().setValue(LanternBlock.HANGING, true);
        BlockState standingLantern = Blocks.LANTERN.defaultBlockState();
        BlockState air = Blocks.AIR.defaultBlockState();

        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();

        // Stage 0: Summit Launch Deck (dz = 0..10, y = topY)
        for (int dz = 0; dz <= 10; dz++) {
            int z = oz + dz;
            for (int dx = -6; dx <= 6; dx++) {
                int x = ox + dx;
                set(level, pos, x, topY - 1, z, Blocks.PACKED_ICE.defaultBlockState());
                set(level, pos, x, topY, z, (Math.abs(dx) <= 4) ? Blocks.SNOW_BLOCK.defaultBlockState() : Blocks.SPRUCE_PLANKS.defaultBlockState());
                for (int dy = 1; dy <= 12; dy++) {
                    set(level, pos, x, topY + dy, z, air);
                }
            }
            if (dz == 2 || dz == 9) {
                for (int dy = 1; dy <= 5; dy++) {
                    set(level, pos, ox - 6, topY + dy, z, Blocks.SPRUCE_LOG.defaultBlockState());
                    set(level, pos, ox + 6, topY + dy, z, Blocks.SPRUCE_LOG.defaultBlockState());
                }
                for (int dx = -6; dx <= 6; dx++) {
                    set(level, pos, ox + dx, topY + 6, z, Blocks.SPRUCE_LOG.defaultBlockState());
                }
                set(level, pos, ox - 4, topY + 5, z, hangingLantern);
                set(level, pos, ox + 4, topY + 5, z, hangingLantern);
            }
        }

        // Stage 1: Giant Frozen Peak S-Curve Sled Chute (dz = 11..95, drops 46 blocks!)
        int lastCx = ox;
        int curY = topY;
        for (int dz = 11; dz <= 95; dz++) {
            int z = oz + dz;
            double progress = (dz - 10) / 85.0;
            int y = topY - (int) Math.round(progress * 46.0);
            int cx = ox + (int) Math.round(Math.sin((dz - 10) * 0.075) * 6.0);
            lastCx = cx;
            curY = y;

            for (int dx = -8; dx <= 8; dx++) {
                int x = cx + dx;
                int adx = Math.abs(dx);
                if (adx <= 5) {
                    set(level, pos, x, y - 2, z, Blocks.STONE.defaultBlockState());
                    set(level, pos, x, y - 1, z, Blocks.PACKED_ICE.defaultBlockState());
                    BlockState top;
                    if (adx <= 2 && ((dz / 3) % 2 == 0)) {
                        top = Blocks.POWDER_SNOW.defaultBlockState();
                    } else if (adx <= 1) {
                        top = Blocks.PACKED_ICE.defaultBlockState();
                    } else {
                        top = Blocks.SNOW_BLOCK.defaultBlockState();
                    }
                    set(level, pos, x, y, z, top);
                    for (int dy = 1; dy <= 12; dy++) {
                        set(level, pos, x, y + dy, z, air);
                    }
                } else if (adx == 6) {
                    set(level, pos, x, y - 1, z, Blocks.PACKED_ICE.defaultBlockState());
                    set(level, pos, x, y, z, Blocks.PACKED_ICE.defaultBlockState());
                    set(level, pos, x, y + 1, z, Blocks.SNOW_BLOCK.defaultBlockState());
                    for (int dy = 2; dy <= 12; dy++) {
                        set(level, pos, x, y + dy, z, air);
                    }
                } else if (adx == 7) {
                    set(level, pos, x, y, z, Blocks.PACKED_ICE.defaultBlockState());
                    set(level, pos, x, y + 1, z, Blocks.PACKED_ICE.defaultBlockState());
                    set(level, pos, x, y + 2, z, Blocks.SNOW_BLOCK.defaultBlockState());
                    if (dz % 12 == 0) {
                        set(level, pos, x, y + 3, z, Blocks.SPRUCE_FENCE.defaultBlockState());
                        set(level, pos, x, y + 4, z, standingLantern);
                    }
                    for (int dy = 5; dy <= 12; dy++) {
                        set(level, pos, x, y + dy, z, air);
                    }
                }
            }
        }

        // Stage 2: 26.4 Deep Freeze Ice Cave + Brittle Ice Bridge (dz = 96..140, drops 18 blocks!)
        int caveStartY = curY;
        for (int dz = 96; dz <= 140; dz++) {
            int z = oz + dz;
            double progress = (dz - 95) / 45.0;
            int y = caveStartY - (int) Math.round(progress * 18.0);
            curY = y;
            for (int dx = -7; dx <= 7; dx++) {
                int x = lastCx + dx;
                int adx = Math.abs(dx);
                // Chasm floor far below bridge
                set(level, pos, x, y - 6, z, ((dx + dz) % 3 == 0) ? Blocks.BLUE_ICE.defaultBlockState() : Blocks.PACKED_ICE.defaultBlockState());
                // Open chasm air between bridge and cavern floor
                for (int dy = -5; dy <= -1; dy++) {
                    set(level, pos, x, y + dy, z, air);
                }
                if (adx <= 3) {
                    set(level, pos, x, y, z, brittleIce.defaultBlockState());
                } else if (adx <= 5) {
                    set(level, pos, x, y, z, air);
                } else {
                    for (int dy = -5; dy <= 9; dy++) {
                        BlockState wall = ((dx + dy + dz) % 4 == 0) ? Blocks.CALCITE.defaultBlockState()
                                : (dy < 1 ? Blocks.BLUE_ICE.defaultBlockState() : Blocks.PACKED_ICE.defaultBlockState());
                        set(level, pos, x, y + dy, z, wall);
                    }
                }
                int archH = 9 - (adx / 2);
                for (int dy = 1; dy < archH; dy++) {
                    if (adx < 6) {
                        set(level, pos, x, y + dy, z, air);
                    }
                }
                set(level, pos, x, y + archH, z, (dz % 5 == 0) ? Blocks.CALCITE.defaultBlockState() : Blocks.PACKED_ICE.defaultBlockState());
            }
            if (dz % 10 == 0) {
                set(level, pos, lastCx - 4, y + 6, z, hangingLantern);
                set(level, pos, lastCx + 4, y + 6, z, hangingLantern);
            }
        }

        // Stage 3: Sparking Stone Stairway (dz = 141..164) & Flat Mob Bowling Arena (dz = 165..178)
        int stairStartY = curY;
        for (int dz = 141; dz <= 164; dz++) {
            int z = oz + dz;
            int y = stairStartY - (dz - 140) / 2;
            curY = y;
            for (int dx = -5; dx <= 5; dx++) {
                int x = lastCx + dx;
                set(level, pos, x, y - 1, z, Blocks.DEEPSLATE.defaultBlockState());
                if (Math.abs(dx) <= 4) {
                    set(level, pos, x, y, z, (dz % 2 == 0) ? stairNorth : Blocks.COBBLESTONE.defaultBlockState());
                } else {
                    set(level, pos, x, y, z, Blocks.STONE_BRICKS.defaultBlockState());
                    set(level, pos, x, y + 1, z, Blocks.STONE_BRICKS.defaultBlockState());
                    if (dz % 6 == 0) {
                        set(level, pos, x, y + 2, z, standingLantern);
                    }
                }
                for (int dy = 2; dy <= 10; dy++) {
                    set(level, pos, x, y + dy, z, air);
                }
            }
        }

        int arenaY = curY;
        for (int dz = 165; dz <= 178; dz++) {
            int z = oz + dz;
            for (int dx = -6; dx <= 6; dx++) {
                int x = lastCx + dx;
                set(level, pos, x, arenaY - 1, z, Blocks.DEEPSLATE.defaultBlockState());
                set(level, pos, x, arenaY, z, (Math.abs(dx) == 6) ? Blocks.STONE_BRICKS.defaultBlockState() : Blocks.SMOOTH_STONE.defaultBlockState());
                if (Math.abs(dx) == 6) {
                    set(level, pos, x, arenaY + 1, z, Blocks.STONE_BRICKS.defaultBlockState());
                    if (dz % 5 == 0) {
                        set(level, pos, x, arenaY + 2, z, standingLantern);
                    }
                }
                for (int dy = 1; dy <= 10; dy++) {
                    if (!(Math.abs(dx) == 6 && dy <= 2)) {
                        set(level, pos, x, arenaY + dy, z, air);
                    }
                }
            }
        }

        // Spawn 6 bowling-pin Skeletons in a crisp triangle formation!
        int[][] pinOffsets = {
                {0, 170}, {-2, 172}, {2, 172}, {-3, 175}, {0, 175}, {3, 175}
        };
        for (int[] pin : pinOffsets) {
            //? if >=26.4 {
            Skeleton skel = net.minecraft.world.entity.EntityTypes.SKELETON.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
            //?} else if >=26.1 {
            /*Skeleton skel = EntityType.SKELETON.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
            *///?} else {
            /*Skeleton skel = EntityType.SKELETON.create(level);
            *///?}
            if (skel != null) {
                skel.setPos(lastCx + pin[0] + 0.5, arenaY + 1.0, oz + pin[1] + 0.5);
                skel.setYRot(180.0f);
                skel.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
                //? if >=26.1 {
                skel.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 20 * 600, 10, false, false));
                //?} else {
                /*skel.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 20 * 600, 10, false, false));
                *///?}
                level.addFreshEntity(skel);
            }
        }

        // Stage 4: Blue-Ice Mega Jump Ramp -> Glacial Lake Hydroplane -> Oak Pier Finish (dz = 179..228)
        for (int dz = 179; dz <= 194; dz++) {
            int z = oz + dz;
            int y = arenaY - ((dz - 178) / 4);
            for (int dx = -5; dx <= 5; dx++) {
                int x = lastCx + dx;
                set(level, pos, x, y - 1, z, Blocks.PACKED_ICE.defaultBlockState());
                set(level, pos, x, y, z, (Math.abs(dx) <= 4) ? Blocks.BLUE_ICE.defaultBlockState() : Blocks.SNOW_BLOCK.defaultBlockState());
                for (int dy = 1; dy <= 10; dy++) {
                    set(level, pos, x, y + dy, z, air);
                }
            }
        }

        int lakeY = arenaY - 5;
        for (int dz = 195; dz <= 214; dz++) {
            int z = oz + dz;
            for (int dx = -8; dx <= 8; dx++) {
                int x = lastCx + dx;
                set(level, pos, x, lakeY - 2, z, Blocks.PACKED_ICE.defaultBlockState());
                set(level, pos, x, lakeY - 1, z, Blocks.WATER.defaultBlockState());
                set(level, pos, x, lakeY, z, (Math.abs(dx) >= 7) ? Blocks.SNOW_BLOCK.defaultBlockState() : Blocks.WATER.defaultBlockState());
                for (int dy = 1; dy <= 12; dy++) {
                    set(level, pos, x, lakeY + dy, z, air);
                }
            }
        }

        for (int dz = 215; dz <= 228; dz++) {
            int z = oz + dz;
            for (int dx = -6; dx <= 6; dx++) {
                int x = lastCx + dx;
                set(level, pos, x, lakeY - 1, z, Blocks.OAK_LOG.defaultBlockState());
                set(level, pos, x, lakeY, z, Blocks.OAK_PLANKS.defaultBlockState());
                for (int dy = 1; dy <= 10; dy++) {
                    set(level, pos, x, lakeY + dy, z, air);
                }
            }
            if (dz == 216 || dz == 226) {
                set(level, pos, lastCx - 6, lakeY + 1, z, Blocks.OAK_LOG.defaultBlockState());
                set(level, pos, lastCx - 6, lakeY + 2, z, standingLantern);
                set(level, pos, lastCx + 6, lakeY + 1, z, Blocks.OAK_LOG.defaultBlockState());
                set(level, pos, lastCx + 6, lakeY + 2, z, standingLantern);
            }
        }

        // Equip a freshly waxed Shield in offhand (or main hand) + Honeycombs!
        if (!ShieldDetector.isValidShield(player.getOffhandItem(), dev.shieldslide.ShieldSlide.config())
                && !ShieldDetector.isValidShield(player.getMainHandItem(), dev.shieldslide.ShieldSlide.config())) {
            ItemStack waxedShield = new ItemStack(Items.SHIELD);
            ShieldSlideComponents.setWaxTicks(waxedShield, 1200);
            player.setItemInHand(InteractionHand.OFF_HAND, waxedShield);
        }
        player.getInventory().add(new ItemStack(Items.HONEYCOMB, 8));

        // Teleport straight to Summit Launch Deck facing down the mountain (+Z)!
        teleport(player, level, ox + 0.5, topY + 1.1, oz + 3.5, 0.0f, 16.0f);
        player.resetFallDistance();
        player.sendSystemMessage(Component.literal("[ShieldSlide] 228-block alpine test track built! Jump & press Shift + Right-Click (or your Shield Surf key) to sled down!")
                .withStyle(ChatFormatting.AQUA));
    }

    private static void set(ServerLevel level, BlockPos.MutableBlockPos pos, int x, int y, int z, BlockState state) {
        pos.set(x, y, z);
        level.setBlock(pos, state, 2);
    }

    private static Block resolveBrittleIce() {
        //? if >=26.4 {
        return BuiltInRegistries.BLOCK.getOptional(Identifier.withDefaultNamespace("brittle_ice")).orElse(Blocks.BLUE_ICE);
        //?} else if >=26.1 {
        /*return BuiltInRegistries.BLOCK.getOptional(Identifier.withDefaultNamespace("brittle_ice")).orElse(Blocks.BLUE_ICE);
        *///?} else {
        /*return BuiltInRegistries.BLOCK.getOptional(ResourceLocation.withDefaultNamespace("brittle_ice")).orElse(Blocks.BLUE_ICE);
        *///?}
    }

    private static ServerLevel getServerLevel(ServerPlayer player) {
        //? if >=26.1 {
        return player.level();
        //?} else {
        /*return player.serverLevel();
        *///?}
    }

    private static void teleport(ServerPlayer player, ServerLevel level, double x, double y, double z, float yaw, float pitch) {
        //? if >=26.1 {
        player.teleportTo(level, x, y, z, Collections.emptySet(), yaw, pitch, true);
        //?} else {
        /*player.teleportTo(level, x, y, z, yaw, pitch);
        *///?}
    }
}
