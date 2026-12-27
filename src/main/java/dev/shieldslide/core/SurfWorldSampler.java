package dev.shieldslide.core;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.PowderSnowBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.SnowLayerBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Shared client + server terrain, surface, and multi-point slope sampler.
 * Ensures client prediction and server authority agree on slopes, snow layers,
 * powder snow, water hydroplaning, and cushioned slope landings.
 */
public final class SurfWorldSampler {
    private SurfWorldSampler() {
    }

    public record GroundSample(
            SurfaceCategory category,
            double slopeDrop,
            boolean onSlope,
            boolean gentleStepDown,
            boolean uphillStep,
            boolean inPowderSnow,
            double powderTopY,
            boolean overWater,
            double waterTopY,
            BlockPos surfacePos
    ) {
    }

    public static GroundSample sample(Level level, Player player, double vx, double vz) {
        BlockPos feetPos = player.blockPosition();
        BlockPos belowPos = feetPos.below();
        BlockState insideState = level.getBlockState(feetPos);
        BlockState belowState = level.getBlockState(belowPos);
        BlockPos surfacePos = isSurfaceCandidate(insideState) ? feetPos : belowPos;

        boolean inPowderSnow = insideState.is(ShieldSlideTags.POWDER_SNOW_SURFACES)
                || belowState.is(ShieldSlideTags.POWDER_SNOW_SURFACES);
        double powderTopY = (insideState.is(ShieldSlideTags.POWDER_SNOW_SURFACES) ? feetPos.getY() : belowPos.getY()) + 1.0;

        boolean insideWater = insideState.getFluidState().is(FluidTags.WATER);
        boolean belowWater = belowState.getFluidState().is(FluidTags.WATER);
        boolean overWater = insideWater || belowWater;
        double waterTopY = (insideWater ? feetPos.getY() : belowPos.getY()) + 0.96;

        SurfaceCategory category = classifySurface(insideState, belowState, player.onGround(), overWater, inPowderSnow);

        double curLen = Math.hypot(vx, vz);
        double lookRad = Math.toRadians(player.getYRot());
        double headX = curLen > 0.05 ? vx / curLen : -Math.sin(lookRad);
        double headZ = curLen > 0.05 ? vz / curLen : Math.cos(lookRad);

        double h0 = sampleColumnTopY(level, player.getX(), player.getY(), player.getZ());
        double h1 = sampleColumnTopY(level, player.getX() + headX * 1.2, player.getY(), player.getZ() + headZ * 1.2);
        double h2 = sampleColumnTopY(level, player.getX() + headX * 2.4, player.getY(), player.getZ() + headZ * 2.4);

        double ahead;
        if (!Double.isNaN(h1) && !Double.isNaN(h2)) {
            ahead = Math.min(h1, h2);
        } else if (!Double.isNaN(h1)) {
            ahead = h1;
        } else {
            ahead = h2;
        }

        double refY = Double.isNaN(h0) ? player.getY() : h0;
        double slopeDrop = !Double.isNaN(ahead) ? (refY - ahead) : 0.0;
        boolean stairOrSlab = isStairOrSlab(insideState) || isStairOrSlab(belowState);
        boolean onSlope = slopeDrop > 0.12 || stairOrSlab;
        boolean gentleStepDown = slopeDrop > 0.12 && slopeDrop <= 1.35;
        boolean uphillStep = slopeDrop < -0.20;

        return new GroundSample(
                category,
                slopeDrop,
                onSlope,
                gentleStepDown,
                uphillStep,
                inPowderSnow,
                powderTopY,
                overWater,
                waterTopY,
                surfacePos
        );
    }

    public static double sampleColumnTopY(Level level, double x, double refY, double z) {
        int bx = Mth.floor(x);
        int bz = Mth.floor(z);
        int baseY = Mth.floor(refY);
        BlockPos.MutableBlockPos mpos = new BlockPos.MutableBlockPos();
        for (int dy = 2; dy >= -3; dy--) {
            int y = baseY + dy;
            mpos.set(bx, y, bz);
            BlockState state = level.getBlockState(mpos);
            if (state.isAir()) {
                continue;
            }
            if (state.getBlock() instanceof SnowLayerBlock && state.hasProperty(SnowLayerBlock.LAYERS)) {
                return y + state.getValue(SnowLayerBlock.LAYERS) * 0.125;
            }
            if (state.getBlock() instanceof PowderSnowBlock || state.is(ShieldSlideTags.POWDER_SNOW_SURFACES)) {
                return y + 1.0;
            }
            VoxelShape shape = state.getCollisionShape(level, mpos);
            if (!shape.isEmpty()) {
                return y + shape.max(Direction.Axis.Y);
            }
            if (state.getFluidState().is(FluidTags.WATER)) {
                return y + 0.90;
            }
        }
        return Double.NaN;
    }

    /**
     * Checks the actual landing footprint & surrounding blocks for snow, ice, water,
     * stairs/slabs, or a downhill step-off so slope falls never unfairly hurt the player.
     */
    public static boolean isCushionedLanding(Level level, BlockPos feetPos) {
        int[][] offsets = {
                {0, 0}, {0, -1},
                {1, 0}, {-1, 0}, {0, 1}, {0, -1},
        };
        double centerTop = sampleColumnTopY(level, feetPos.getX() + 0.5, feetPos.getY(), feetPos.getZ() + 0.5);
        for (int[] off : offsets) {
            BlockPos p = feetPos.offset(off[0], off[1], 0);
            if (isSoftLandingBlock(level.getBlockState(p))) {
                return true;
            }
            if (isSoftLandingBlock(level.getBlockState(p.below()))) {
                return true;
            }
        }
        BlockPos[] cardinals = {feetPos.north(), feetPos.south(), feetPos.east(), feetPos.west()};
        for (BlockPos c : cardinals) {
            if (isSoftLandingBlock(level.getBlockState(c)) || isSoftLandingBlock(level.getBlockState(c.below()))) {
                return true;
            }
            double neighborTop = sampleColumnTopY(level, c.getX() + 0.5, feetPos.getY(), c.getZ() + 0.5);
            if (!Double.isNaN(neighborTop) && !Double.isNaN(centerTop) && (centerTop - neighborTop) >= 0.25) {
                return true;
            }
        }
        return false;
    }

    public static boolean isSoftLandingBlock(BlockState state) {
        return state.is(ShieldSlideTags.SNOW_SURFACES)
                || state.is(ShieldSlideTags.POWDER_SNOW_SURFACES)
                || state.is(ShieldSlideTags.ICE_SURFACES)
                || state.is(ShieldSlideTags.BRITTLE_ICE)
                || state.getFluidState().is(FluidTags.WATER)
                || isStairOrSlab(state);
    }

    public static SurfaceCategory classifySurface(
            BlockState inside,
            BlockState below,
            boolean onGround,
            boolean overWater,
            boolean inPowderSnow
    ) {
        if (inPowderSnow) {
            return SurfaceCategory.SNOW;
        }
        if (inside.is(ShieldSlideTags.BRAKE_SURFACES) || below.is(ShieldSlideTags.BRAKE_SURFACES)) {
            return SurfaceCategory.BRAKE;
        }
        if (overWater && !onGround) {
            return SurfaceCategory.WATER;
        }
        if (!onGround) {
            return SurfaceCategory.AIR;
        }
        BlockState check = isSurfaceCandidate(inside) ? inside : below;
        if (check.is(ShieldSlideTags.BRITTLE_ICE) || below.is(ShieldSlideTags.BRITTLE_ICE)) {
            return SurfaceCategory.BRITTLE_ICE;
        }
        if (check.is(ShieldSlideTags.ICE_SURFACES) || below.is(ShieldSlideTags.ICE_SURFACES)) {
            return SurfaceCategory.ICE;
        }
        if (check.is(ShieldSlideTags.SNOW_SURFACES) || below.is(ShieldSlideTags.SNOW_SURFACES)) {
            return SurfaceCategory.SNOW;
        }
        if (check.is(ShieldSlideTags.MUD_SURFACES) || below.is(ShieldSlideTags.MUD_SURFACES)) {
            return SurfaceCategory.MUD_WET;
        }
        if (check.is(ShieldSlideTags.HARD_SURFACES) || below.is(ShieldSlideTags.HARD_SURFACES)) {
            return SurfaceCategory.HARD;
        }
        if (check.is(ShieldSlideTags.SOFT_SURFACES) || below.is(ShieldSlideTags.SOFT_SURFACES)) {
            return SurfaceCategory.SOFT;
        }
        return SurfaceCategory.SOFT;
    }

    public static boolean isSurfaceCandidate(BlockState state) {
        return state.is(ShieldSlideTags.BRITTLE_ICE)
                || state.is(ShieldSlideTags.ICE_SURFACES)
                || state.is(ShieldSlideTags.SNOW_SURFACES)
                || state.is(ShieldSlideTags.BRAKE_SURFACES)
                || isStairOrSlab(state);
    }

    public static boolean isStairOrSlab(BlockState state) {
        return state.getBlock() instanceof StairBlock
                || state.getBlock() instanceof SlabBlock
                || state.is(BlockTags.STAIRS)
                || state.is(BlockTags.SLABS);
    }
}
