package dev.shieldslide.core;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.block.state.properties.Property;

public final class BrittleIceScheduler {
    private static final class ScheduledCrack {
        final long crackTick;
        final long breakTick;
        boolean cracked;

        ScheduledCrack(long crackTick, long breakTick) {
            this.crackTick = crackTick;
            this.breakTick = breakTick;
            this.cracked = false;
        }
    }

    private final Map<ResourceKey<Level>, Map<BlockPos, ScheduledCrack>> pending = new HashMap<>();

    public void schedule(ServerLevel level, BlockPos pos, int breakDelayTicks) {
        if (breakDelayTicks <= 0) {
            return;
        }
        ResourceKey<Level> dim = level.dimension();
        Map<BlockPos, ScheduledCrack> dimMap = pending.computeIfAbsent(dim, k -> new HashMap<>());
        BlockPos immutable = pos.immutable();
        if (dimMap.containsKey(immutable)) {
            return;
        }
        long now = level.getGameTime();
        long crackAt = now + Math.max(1, breakDelayTicks / 2);
        long breakAt = now + breakDelayTicks;
        dimMap.put(immutable, new ScheduledCrack(crackAt, breakAt));
    }

    public void tick(MinecraftServer server) {
        if (pending.isEmpty()) {
            return;
        }
        Iterator<Map.Entry<ResourceKey<Level>, Map<BlockPos, ScheduledCrack>>> dimIt = pending.entrySet().iterator();
        while (dimIt.hasNext()) {
            Map.Entry<ResourceKey<Level>, Map<BlockPos, ScheduledCrack>> dimEntry = dimIt.next();
            ServerLevel level = server.getLevel(dimEntry.getKey());
            if (level == null) {
                dimIt.remove();
                continue;
            }
            long now = level.getGameTime();
            Map<BlockPos, ScheduledCrack> blocks = dimEntry.getValue();
            Iterator<Map.Entry<BlockPos, ScheduledCrack>> it = blocks.entrySet().iterator();
            while (it.hasNext()) {
                Map.Entry<BlockPos, ScheduledCrack> entry = it.next();
                BlockPos pos = entry.getKey();
                ScheduledCrack task = entry.getValue();
                if (!level.isLoaded(pos)) {
                    it.remove();
                    continue;
                }
                BlockState state = level.getBlockState(pos);
                if (!state.is(ShieldSlideTags.BRITTLE_ICE)) {
                    it.remove();
                    continue;
                }
                if (!task.cracked && now >= task.crackTick) {
                    task.cracked = true;
                    advanceCrackStage(level, pos, state);
                }
                if (now >= task.breakTick) {
                    level.destroyBlock(pos, false);
                    //? if >=26.4 {
                    level.playSound(null, pos, SoundEvents.ICE_BALL_BREAK, SoundSource.BLOCKS, 0.75f, 1.35f);
                    //?} else {
                    /*level.playSound(null, pos, SoundEvents.GLASS_BREAK, SoundSource.BLOCKS, 0.75f, 1.35f);
                    *///?}
                    it.remove();
                }
            }
            if (blocks.isEmpty()) {
                dimIt.remove();
            }
        }
    }

    public void clear() {
        pending.clear();
    }

    private static void advanceCrackStage(ServerLevel level, BlockPos pos, BlockState state) {
        for (Property<?> prop : state.getProperties()) {
            if (prop instanceof IntegerProperty intProp && "age".equals(intProp.getName())) {
                int current = state.getValue(intProp);
                int max = intProp.getPossibleValues().stream().mapToInt(Integer::intValue).max().orElse(current);
                if (current < max) {
                    level.setBlock(pos, state.setValue(intProp, Math.min(max, current + 1)), 3);
                }
                break;
            }
        }
        //? if >=26.4 {
        level.playSound(null, pos, SoundEvents.BRITTLE_ICE_CRACK, SoundSource.BLOCKS, 0.65f, 1.15f);
        //?} else {
        /*level.playSound(null, pos, SoundEvents.GLASS_HIT, SoundSource.BLOCKS, 0.65f, 1.55f);
        *///?}
        level.sendParticles(
                new BlockParticleOption(ParticleTypes.BLOCK, state),
                pos.getX() + 0.5,
                pos.getY() + 1.02,
                pos.getZ() + 0.5,
                8,
                0.28,
                0.08,
                0.28,
                0.06
        );
    }
}
