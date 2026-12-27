package dev.shieldslide.core;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.config.ShieldSlideConfig;
import dev.shieldslide.item.ShieldSlideComponents;
import dev.shieldslide.network.C2S_SurfActionPayload;
import dev.shieldslide.network.S2C_SurfEffectPayload;
import dev.shieldslide.network.S2C_SurfStatePayload;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
//? if >=26.1 {
import net.minecraft.resources.Identifier;
//?} else {
/*import net.minecraft.resources.ResourceLocation;
*///?}

public final class ServerSurfManager {
    //? if >=26.1 {
    private static final Identifier STEP_HEIGHT_MOD_ID = ShieldSlide.id("surf_step_height");
    private static final Identifier FOV_SPEED_MOD_ID = ShieldSlide.id("surf_fov_speed");
    //?} else {
    /*private static final ResourceLocation STEP_HEIGHT_MOD_ID = ShieldSlide.id("surf_step_height");
    private static final ResourceLocation FOV_SPEED_MOD_ID = ShieldSlide.id("surf_fov_speed");
    *///?}

    private static final int MOUNT_DURATION_TICKS = 4;
    private static final int SPIN_DURATION_TICKS = 12;
    private static final int MAX_STALL_TICKS = 8;

    private static final class SurfSession {
        SurfState state = SurfState.MOUNTING;
        SurfaceCategory surface = SurfaceCategory.AIR;
        InteractionHand hand = InteractionHand.MAIN_HAND;
        int mountTicks = 0;
        int activeTicks = 0;
        int wearCounter = 0;
        int spinTicks = 0;
        int spinCooldownTicks = 0;
        int hydroplaneTicks = 0;
        int stallTicks = 0;
        int syncCounter = 0;
        float inputForward = 0.0f;
        float inputStrafe = 0.0f;
        float inputYaw = 0.0f;
        float slopePitch = 0.0f;
        float carveRoll = 0.0f;
        double speed = 0.0;
        boolean carving = false;
        boolean waxed = false;
        int waxTicks = 0;
        boolean onSlope = false;
        double vx = 0.0;
        double vz = 0.0;
        final Map<UUID, Long> recentBowls = new HashMap<>();
        String lastDimension = "";
    }

    private final Map<UUID, SurfSession> sessions = new HashMap<>();
    private final Map<UUID, Long> lastTriggerTick = new HashMap<>();
    private final BrittleIceScheduler brittleIce = new BrittleIceScheduler();
    private final Set<UUID> fallDamageGuard = new HashSet<>();

    public void handleAction(ServerPlayer player, C2S_SurfActionPayload payload) {
        ShieldSlideConfig cfg = ShieldSlide.config();
        if (!cfg.enabled || player == null || !player.isAlive()) {
            return;
        }
        float yaw = Float.isFinite(payload.yaw()) ? payload.yaw() : player.getYRot();
        float fwd = clampInput(payload.moveForward());
        float strafe = clampInput(payload.moveStrafe());

        switch (payload.actionOrdinal()) {
            case C2S_SurfActionPayload.ACTION_START_SURF -> tryStartSurf(player, fwd, strafe, yaw);
            case C2S_SurfActionPayload.ACTION_STOP_SURF -> stopSurf(player, true);
            case C2S_SurfActionPayload.ACTION_INPUT_TICK -> {
                SurfSession s = sessions.get(player.getUUID());
                if (s != null) {
                    s.inputForward = fwd;
                    s.inputStrafe = strafe;
                    s.inputYaw = yaw;
                }
            }
            case C2S_SurfActionPayload.ACTION_SPIN_BOOST -> trySpinBoost(player);
            case C2S_SurfActionPayload.ACTION_RAMP_JUMP -> tryRampJump(player);
            default -> {
            }
        }
    }

    private void tryStartSurf(ServerPlayer player, float fwd, float strafe, float yaw) {
        if (sessions.containsKey(player.getUUID())) {
            return;
        }
        long now = getServerLevel(player).getGameTime();
        if (now - lastTriggerTick.getOrDefault(player.getUUID(), -100L) < 8L) {
            return;
        }
        if (player.isSpectator() || player.isPassenger() || player.getAbilities().flying || player.isFallFlying()) {
            return;
        }
        ShieldSlideConfig cfg = ShieldSlide.config();
        InteractionHand hand = ShieldDetector.findShieldHand(player, cfg);
        if (hand == null) {
            return;
        }
        ItemStack stack = player.getItemInHand(hand);
        if (stack.isEmpty()) {
            return;
        }
        lastTriggerTick.put(player.getUUID(), now);
        if (player.isUsingItem()) {
            player.stopUsingItem();
        }

        SurfSession s = new SurfSession();
        s.state = SurfState.MOUNTING;
        s.hand = hand;
        s.mountTicks = MOUNT_DURATION_TICKS;
        s.inputForward = fwd;
        s.inputStrafe = strafe;
        s.inputYaw = yaw;
        s.waxTicks = ShieldSlideComponents.getWaxTicks(stack);
        s.waxed = s.waxTicks > 0;
        s.lastDimension = getServerLevel(player).dimension().toString();

        Vec3 delta = player.getDeltaMovement();
        double initialHoriz = Math.hypot(delta.x, delta.z);
        double rad = Math.toRadians(yaw);
        double dirX = -Math.sin(rad);
        double dirZ = Math.cos(rad);
        double launchSpeed = Math.max(initialHoriz, 0.34);
        s.vx = dirX * launchSpeed;
        s.vz = dirZ * launchSpeed;
        s.speed = launchSpeed;

        sessions.put(player.getUUID(), s);
        applyStepHeightModifier(player);
        player.setPose(Pose.CROUCHING);

        // Give a crisp forward kick on mount
        player.setDeltaMovement(s.vx, Math.max(delta.y, 0.08), s.vz);
        syncPlayerMotion(player);
        sendEffect(player, S2C_SurfEffectPayload.EFFECT_MOUNT, 1.0f);
        broadcastState(player, s);
    }

    public void stopSurf(ServerPlayer player, boolean playEffect) {
        SurfSession s = sessions.remove(player.getUUID());
        if (s == null) {
            return;
        }
        removeTransientModifiers(player);
        if (player.isAlive() && player.getPose() == Pose.CROUCHING) {
            player.setPose(Pose.STANDING);
        }
        if (playEffect) {
            sendEffect(player, S2C_SurfEffectPayload.EFFECT_DISMOUNT, (float) s.speed);
        }
        broadcastIdleState(player, s.hand == InteractionHand.OFF_HAND);
    }

    private void trySpinBoost(ServerPlayer player) {
        ShieldSlideConfig cfg = ShieldSlide.config();
        if (!cfg.enableSpinBoost) {
            return;
        }
        SurfSession s = sessions.get(player.getUUID());
        if (s == null || !s.state.isActive() || s.spinCooldownTicks > 0) {
            return;
        }
        s.spinTicks = SPIN_DURATION_TICKS;
        s.spinCooldownTicks = cfg.spinBoostCooldownTicks;

        double rad = Math.toRadians(s.inputYaw);
        double dirX = -Math.sin(rad);
        double dirZ = Math.cos(rad);
        double boostSpeed = Math.min(cfg.maxSpeedBlocksPerTick, Math.max(s.speed, 0.42) + SurfPhysicsMath.SPIN_BOOST_IMPULSE);
        s.vx = dirX * boostSpeed;
        s.vz = dirZ * boostSpeed;
        s.speed = boostSpeed;

        Vec3 dm = player.getDeltaMovement();
        player.setDeltaMovement(s.vx, Math.max(dm.y, 0.14), s.vz);
        syncPlayerMotion(player);

        ServerLevel level = getServerLevel(player);
        AABB box = player.getBoundingBox().inflate(2.2, 0.8, 2.2);
        List<LivingEntity> nearby = level.getEntitiesOfClass(LivingEntity.class, box,
                e -> e != player && e.isAlive() && (e instanceof Enemy || e.getBbHeight() <= 2.1f));
        for (LivingEntity target : nearby) {
            Vec3 away = target.position().subtract(player.position());
            double len = Math.hypot(away.x, away.z);
            double nx = len > 1e-4 ? away.x / len : dirX;
            double nz = len > 1e-4 ? away.z / len : dirZ;
            target.push(nx * 0.95, 0.36, nz * 0.95);
            syncMobMotion(target);
        }
        level.sendParticles(ParticleTypes.CLOUD, player.getX(), player.getY() + 0.35, player.getZ(), 12, 0.65, 0.1, 0.65, 0.08);
        sendEffect(player, S2C_SurfEffectPayload.EFFECT_SPIN_BOOST, 1.0f);
        broadcastState(player, s);
    }

    private void tryRampJump(ServerPlayer player) {
        SurfSession s = sessions.get(player.getUUID());
        if (s == null || !s.state.isActive()) {
            return;
        }
        if (!player.onGround() && !s.onSlope && s.surface != SurfaceCategory.WATER) {
            return;
        }
        SurfPhysicsMath.RampJumpResult jr = SurfPhysicsMath.computeRampJump(s.vx, s.vz);
        player.setDeltaMovement(jr.vx(), jr.vy(), jr.vz());
        syncPlayerMotion(player);
        s.state = SurfState.AIRBORNE_SURF;
        s.surface = SurfaceCategory.AIR;
        broadcastState(player, s);
    }

    public void onServerTick(MinecraftServer server) {
        brittleIce.tick(server);
        if (sessions.isEmpty()) {
            return;
        }
        ShieldSlideConfig cfg = ShieldSlide.config();
        Iterator<Map.Entry<UUID, SurfSession>> it = sessions.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<UUID, SurfSession> entry = it.next();
            ServerPlayer player = server.getPlayerList().getPlayer(entry.getKey());
            SurfSession s = entry.getValue();
            if (player == null || !player.isAlive()) {
                if (player != null) {
                    removeTransientModifiers(player);
                }
                it.remove();
                continue;
            }
            if (!cfg.enabled || !tickSession(player, s, cfg)) {
                removeTransientModifiers(player);
                if (player.isAlive() && player.getPose() == Pose.CROUCHING) {
                    player.setPose(Pose.STANDING);
                }
                sendEffect(player, S2C_SurfEffectPayload.EFFECT_DISMOUNT, (float) s.speed);
                broadcastIdleState(player, s.hand == InteractionHand.OFF_HAND);
                it.remove();
            }
        }
    }

    private boolean tickSession(ServerPlayer player, SurfSession s, ShieldSlideConfig cfg) {
        ServerLevel level = getServerLevel(player);
        String dimKey = level.dimension().toString();
        if (!dimKey.equals(s.lastDimension)) {
            return false;
        }
        if (player.isSpectator() || player.isPassenger() || player.getAbilities().flying || player.isFallFlying()) {
            return false;
        }
        ItemStack shield = player.getItemInHand(s.hand);
        if (!ShieldDetector.isValidShield(shield, cfg)) {
            return false;
        }

        s.activeTicks++;
        if (s.spinTicks > 0) {
            s.spinTicks--;
        }
        if (s.spinCooldownTicks > 0) {
            s.spinCooldownTicks--;
        }
        if (s.mountTicks > 0) {
            s.mountTicks--;
            s.state = SurfState.MOUNTING;
        }

        // Keep surf pose clean (without forcing shiftKeyDown so Powder Snow glides!)
        if (player.isUsingItem() && player.getUsedItemHand() == s.hand) {
            player.stopUsingItem();
        }
        if (player.getPose() != Pose.CROUCHING) {
            player.setPose(Pose.CROUCHING);
        }

        // Sample ground & slope ahead
        BlockPos feetPos = player.blockPosition();
        BlockPos belowPos = feetPos.below();
        BlockState insideState = level.getBlockState(feetPos);
        BlockState belowState = level.getBlockState(belowPos);
        BlockPos surfacePos = isGroundCandidate(level, feetPos, insideState) ? feetPos : belowPos;
        BlockState surfaceState = level.getBlockState(surfacePos);

        boolean inPowderSnow = insideState.is(ShieldSlideTags.POWDER_SNOW_SURFACES)
                || belowState.is(ShieldSlideTags.POWDER_SNOW_SURFACES);
        boolean overWater = isWaterSurface(insideState, belowState);
        SurfaceCategory category = classifySurface(level, insideState, belowState, player.onGround(), overWater, inPowderSnow);

        // Compute heading direction for slope lookahead
        double curLen = Math.hypot(s.vx, s.vz);
        double lookRad = Math.toRadians(s.inputYaw);
        double headX = curLen > 0.05 ? s.vx / curLen : -Math.sin(lookRad);
        double headZ = curLen > 0.05 ? s.vz / curLen : Math.cos(lookRad);
        BlockPos forwardPos = BlockPos.containing(player.getX() + headX * 0.95, player.getY() + 0.05, player.getZ() + headZ * 0.95);
        boolean stairOrSlab = isStairOrSlab(insideState) || isStairOrSlab(belowState);
        boolean stepDown = isEmptyCollision(level, forwardPos)
                && isEmptyCollision(level, forwardPos.below())
                && !isEmptyCollision(level, forwardPos.below(2));
        boolean uphillStep = !isEmptyCollision(level, forwardPos) && isEmptyCollision(level, forwardPos.above());
        s.onSlope = stairOrSlab || stepDown;

        // Water hydroplaning logic
        if (category == SurfaceCategory.WATER) {
            if (!cfg.enableHydroplaning || !SurfPhysicsMath.canHydroplane(s.speed, s.hydroplaneTicks)) {
                return false;
            }
            s.hydroplaneTicks++;
        } else if (player.onGround()) {
            s.hydroplaneTicks = 0;
        }

        // Deep submerged water cancels surf
        if (player.isUnderWater()) {
            return false;
        }

        // Brake surfaces immediately lock and toss the player slightly forward
        if (category == SurfaceCategory.BRAKE && (player.onGround() || !insideState.getCollisionShape(level, feetPos).isEmpty() || insideState.is(ShieldSlideTags.BRAKE_SURFACES))) {
            Vec3 toss = new Vec3(headX * 0.36, 0.24, headZ * 0.36);
            player.setDeltaMovement(toss);
            syncPlayerMotion(player);
            sendEffect(player, S2C_SurfEffectPayload.EFFECT_BRAKE_TOSS, 1.0f);
            return false;
        }

        // Update surf state
        if (s.mountTicks == 0) {
            s.state = (player.onGround() || inPowderSnow || category == SurfaceCategory.WATER)
                    ? SurfState.SURFING
                    : SurfState.AIRBORNE_SURF;
        }

        // Wax tick countdown (active surfing only)
        if (s.waxTicks > 0) {
            s.waxTicks--;
            ShieldSlideComponents.setWaxTicks(shield, s.waxTicks);
            if (s.waxTicks == 0) {
                s.waxed = false;
                sendEffect(player, S2C_SurfEffectPayload.EFFECT_WAX_EXPIRED, 1.0f);
            }
        } else {
            s.waxed = false;
        }

        boolean wetRain = player.onGround() && level.isRainingAt(feetPos);
        SurfPhysicsMath.PhysicsStepResult step = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                s.vx, s.vz, s.inputYaw, s.inputStrafe,
                category, s.onSlope, uphillStep,
                s.waxed, wetRain,
                cfg.maxSpeedBlocksPerTick, cfg.waxFrictionMultiplier
        ));

        s.vx = step.newVx();
        s.vz = step.newVz();
        s.speed = step.speed();
        s.surface = category;
        s.carving = step.carving();
        s.carveRoll = step.carveRollDeg();
        s.slopePitch = s.onSlope ? 18.0f : (uphillStep ? -10.0f : 0.0f);

        Vec3 curDelta = player.getDeltaMovement();
        double newVy = curDelta.y;
        if (inPowderSnow) {
            double topY = (insideState.is(ShieldSlideTags.POWDER_SNOW_SURFACES) ? feetPos.getY() : belowPos.getY()) + 1.0;
            if (player.getY() < topY) {
                player.setPos(player.getX(), topY, player.getZ());
            }
            newVy = Math.max(0.0, newVy);
            player.setTicksFrozen(0);
        } else if (category == SurfaceCategory.WATER) {
            double waterTopY = (insideState.getFluidState().is(FluidTags.WATER) ? feetPos.getY() : belowPos.getY()) + 0.96;
            if (player.getY() < waterTopY) {
                newVy = Math.max(0.11, newVy);
            } else {
                newVy = Math.min(newVy, 0.03);
            }
        } else if (s.onSlope && newVy <= 0.05 && newVy > -0.6) {
            newVy = step.downwardSnap();
        }

        player.setDeltaMovement(s.vx, newVy, s.vz);
        syncPlayerMotion(player);

        // Subtle vanilla FOV response on Fabric/NeoForge via transient modifier
        if (cfg.enableDynamicFov) {
            applyFovModifier(player, s.speed);
        } else {
            removeFovModifier(player);
        }

        // 26.4 Brittle Ice delayed cracking
        if (cfg.enableBrittleIceCrack && category == SurfaceCategory.BRITTLE_ICE && s.speed >= 0.30) {
            BlockPos brittlePos = insideState.is(ShieldSlideTags.BRITTLE_ICE) ? feetPos : belowPos;
            brittleIce.schedule(level, brittlePos, cfg.brittleIceBreakDelayTicks);
        }

        // Durability wear
        if (!player.isCreative()) {
            int interval = SurfPhysicsMath.computeWearInterval(category, s.waxed, cfg.durabilityWearMultiplier, cfg.waxWearMultiplier);
            if (interval > 0) {
                s.wearCounter++;
                if (s.wearCounter >= interval) {
                    s.wearCounter = 0;
                    damageShield(player, shield, s.hand, 1);
                }
            }
        }

        // Mob bowling
        if (cfg.enableMobBowling && s.speed >= SurfPhysicsMath.BOWLING_MIN_SPEED) {
            handleMobBowling(level, player, s, shield, cfg);
        }

        // Stall / wall-hit auto dismount
        if (s.activeTicks > 10 && (player.horizontalCollision || s.speed < SurfPhysicsMath.DISMOUNT_SPEED_THRESHOLD)) {
            s.stallTicks++;
            if (s.stallTicks >= MAX_STALL_TICKS) {
                return false;
            }
        } else {
            s.stallTicks = 0;
        }

        // Periodic sync every 2 ticks
        s.syncCounter++;
        if (s.syncCounter >= 2) {
            s.syncCounter = 0;
            broadcastState(player, s);
        }
        return true;
    }

    private void handleMobBowling(ServerLevel level, ServerPlayer player, SurfSession s, ItemStack shield, ShieldSlideConfig cfg) {
        long now = level.getGameTime();
        s.recentBowls.entrySet().removeIf(e -> now - e.getValue() > 20L);
        AABB box = player.getBoundingBox().inflate(0.55, 0.25, 0.55);
        List<LivingEntity> targets = level.getEntitiesOfClass(LivingEntity.class, box,
                e -> e != player && e.isAlive() && !e.isInvulnerable());
        if (targets.isEmpty()) {
            return;
        }
        SurfPhysicsMath.BowlingResult bowl = SurfPhysicsMath.computeMobBowling(s.speed, s.waxed, cfg.mobBowlingDurabilityCost);
        if (!bowl.active()) {
            return;
        }
        for (LivingEntity target : targets) {
            if (s.recentBowls.containsKey(target.getUUID())) {
                continue;
            }
            s.recentBowls.put(target.getUUID(), now);
            DamageSource src = level.damageSources().playerAttack(player);
            hurtEntity(level, target, src, bowl.damage());
            double len = Math.max(1e-4, Math.hypot(s.vx, s.vz));
            double sideX = -s.vz / len;
            double sideZ = s.vx / len;
            double sign = ((target.getId() & 1) == 0) ? 1.0 : -1.0;
            target.push(
                    (s.vx / len) * bowl.knockback() * 0.75 + sideX * 0.55 * sign,
                    0.42,
                    (s.vz / len) * bowl.knockback() * 0.75 + sideZ * 0.55 * sign
            );
            syncMobMotion(target);
            if (!player.isCreative() && bowl.durabilityCost() > 0) {
                damageShield(player, shield, s.hand, bowl.durabilityCost());
            }
            sendEffect(player, S2C_SurfEffectPayload.EFFECT_MOB_BOWL, (float) s.speed);
        }
    }

    /**
     * Used on NeoForge LivingFallEvent. Returns modified damage multiplier and applies kinetic surge.
     */
    public float handleNeoForgeFall(Player player, double fallDistance, float rawDamageMul) {
        if (!(player instanceof ServerPlayer serverPlayer)) {
            return rawDamageMul;
        }
        SurfSession s = sessions.get(serverPlayer.getUUID());
        if (s == null || !s.state.isActive()) {
            return rawDamageMul;
        }
        ShieldSlideConfig cfg = ShieldSlide.config();
        float estimatedDamage = (float) Math.max(0.0, fallDistance - 3.0) * rawDamageMul;
        SurfPhysicsMath.FallCushionResult cushion = SurfPhysicsMath.computeSlopeFall(
                fallDistance, estimatedDamage, s.onSlope, true, cfg.slopeFallReduction, cfg.flatFallReduction);
        if (cushion.kineticHorizontalBoost() > 0.0) {
            applyKineticSurge(serverPlayer, s, cushion.kineticHorizontalBoost(), cfg.maxSpeedBlocksPerTick);
        }
        return rawDamageMul * cushion.damageMultiplier();
    }

    /**
     * Used on Fabric ServerLivingEntityEvents.ALLOW_DAMAGE. Re-applies reduced fall damage safely.
     */
    public boolean allowFabricDamage(LivingEntity entity, DamageSource source, float amount) {
        if (!(entity instanceof ServerPlayer player)) {
            return true;
        }
        if (fallDamageGuard.contains(player.getUUID())) {
            return true;
        }
        SurfSession s = sessions.get(player.getUUID());
        if (s == null || !s.state.isActive()) {
            return true;
        }
        ServerLevel level = getServerLevel(player);
        if (!source.is(net.minecraft.tags.DamageTypeTags.IS_FALL)) {
            // Taking combat/environmental knockback dismounts surfing
            if (amount >= 2.0f) {
                stopSurf(player, true);
            }
            return true;
        }
        ShieldSlideConfig cfg = ShieldSlide.config();
        double fallDist = getFallDistance(player);
        SurfPhysicsMath.FallCushionResult cushion = SurfPhysicsMath.computeSlopeFall(
                fallDist, amount, s.onSlope, true, cfg.slopeFallReduction, cfg.flatFallReduction);
        if (cushion.kineticHorizontalBoost() > 0.0) {
            applyKineticSurge(player, s, cushion.kineticHorizontalBoost(), cfg.maxSpeedBlocksPerTick);
        }
        float reduced = amount * cushion.damageMultiplier();
        if (reduced < amount) {
            fallDamageGuard.add(player.getUUID());
            try {
                if (reduced >= 0.5f) {
                    hurtEntity(level, player, source, reduced);
                }
            } finally {
                fallDamageGuard.remove(player.getUUID());
            }
            return false;
        }
        return true;
    }

    private void applyKineticSurge(ServerPlayer player, SurfSession s, double boost, double maxCap) {
        double len = Math.hypot(s.vx, s.vz);
        double dirX = len > 1e-4 ? s.vx / len : -Math.sin(Math.toRadians(s.inputYaw));
        double dirZ = len > 1e-4 ? s.vz / len : Math.cos(Math.toRadians(s.inputYaw));
        double targetSpeed = Math.min(maxCap, len + boost);
        s.vx = dirX * targetSpeed;
        s.vz = dirZ * targetSpeed;
        s.speed = targetSpeed;
        player.setDeltaMovement(s.vx, Math.max(player.getDeltaMovement().y, 0.0), s.vz);
        syncPlayerMotion(player);
        sendEffect(player, S2C_SurfEffectPayload.EFFECT_SLOPE_CUSHION, (float) boost);
    }

    public void onPlayerDisconnect(ServerPlayer player) {
        sessions.remove(player.getUUID());
        lastTriggerTick.remove(player.getUUID());
        fallDamageGuard.remove(player.getUUID());
        removeTransientModifiers(player);
    }

    private static SurfaceCategory classifySurface(
            ServerLevel level,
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
        BlockState check = isGroundCandidate(level, BlockPos.ZERO, inside) ? inside : below;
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

    private static boolean isGroundCandidate(ServerLevel level, BlockPos pos, BlockState state) {
        return state.is(ShieldSlideTags.BRITTLE_ICE)
                || state.is(ShieldSlideTags.ICE_SURFACES)
                || state.is(ShieldSlideTags.SNOW_SURFACES)
                || state.is(ShieldSlideTags.BRAKE_SURFACES)
                || isStairOrSlab(state);
    }

    private static boolean isWaterSurface(BlockState inside, BlockState below) {
        return inside.getFluidState().is(FluidTags.WATER) || below.getFluidState().is(FluidTags.WATER);
    }

    private static boolean isStairOrSlab(BlockState state) {
        return state.getBlock() instanceof StairBlock
                || state.getBlock() instanceof SlabBlock
                || state.is(BlockTags.STAIRS)
                || state.is(BlockTags.SLABS);
    }

    private static boolean isEmptyCollision(ServerLevel level, BlockPos pos) {
        return level.getBlockState(pos).getCollisionShape(level, pos).isEmpty();
    }

    private static void applyStepHeightModifier(ServerPlayer player) {
        AttributeInstance attr = player.getAttribute(Attributes.STEP_HEIGHT);
        if (attr != null) {
            attr.addOrUpdateTransientModifier(new AttributeModifier(
                    STEP_HEIGHT_MOD_ID, 0.55, AttributeModifier.Operation.ADD_VALUE));
        }
    }

    private static void applyFovModifier(ServerPlayer player, double speed) {
        AttributeInstance attr = player.getAttribute(Attributes.MOVEMENT_SPEED);
        if (attr != null) {
            double norm = Math.max(0.0, Math.min(1.0, (speed - 0.35) / 1.05));
            attr.addOrUpdateTransientModifier(new AttributeModifier(
                    FOV_SPEED_MOD_ID, 0.08 * norm, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    private static void removeFovModifier(ServerPlayer player) {
        AttributeInstance attr = player.getAttribute(Attributes.MOVEMENT_SPEED);
        if (attr != null) {
            attr.removeModifier(FOV_SPEED_MOD_ID);
        }
    }

    private static void removeTransientModifiers(ServerPlayer player) {
        AttributeInstance step = player.getAttribute(Attributes.STEP_HEIGHT);
        if (step != null) {
            step.removeModifier(STEP_HEIGHT_MOD_ID);
        }
        removeFovModifier(player);
    }

    private static void damageShield(ServerPlayer player, ItemStack shield, InteractionHand hand, int amount) {
        if (!shield.isDamageableItem() || amount <= 0) {
            return;
        }
        EquipmentSlot slot = hand == InteractionHand.OFF_HAND ? EquipmentSlot.OFFHAND : EquipmentSlot.MAINHAND;
        shield.hurtAndBreak(amount, player, slot);
    }

    private static void broadcastState(ServerPlayer player, SurfSession s) {
        ShieldSlide.broadcaster().broadcast(player, new S2C_SurfStatePayload(
                player.getId(),
                s.state.ordinal(),
                s.surface.ordinal(),
                s.hand == InteractionHand.OFF_HAND,
                s.waxed,
                s.waxTicks,
                (float) s.speed,
                s.slopePitch,
                s.carveRoll,
                s.spinTicks,
                s.spinCooldownTicks,
                s.carving
        ));
    }

    private static void broadcastIdleState(ServerPlayer player, boolean offhand) {
        ShieldSlide.broadcaster().broadcast(player, new S2C_SurfStatePayload(
                player.getId(),
                SurfState.IDLE.ordinal(),
                SurfaceCategory.AIR.ordinal(),
                offhand,
                false,
                0,
                0.0f,
                0.0f,
                0.0f,
                0,
                0,
                false
        ));
    }

    private static void sendEffect(ServerPlayer player, int effectOrdinal, float intensity) {
        ShieldSlide.broadcaster().broadcastEffect(player, new S2C_SurfEffectPayload(
                effectOrdinal,
                player.getX(),
                player.getY(),
                player.getZ(),
                intensity
        ));
    }

    private static void syncPlayerMotion(ServerPlayer player) {
        player.connection.send(new ClientboundSetEntityMotionPacket(player));
    }

    private static void syncMobMotion(LivingEntity mob) {
        //? if >=26.1 {
        mob.needsSync = true;
        //?} else {
        /*mob.hurtMarked = true;
        *///?}
    }

    private static double getFallDistance(Player player) {
        return player.fallDistance;
    }

    private static ServerLevel getServerLevel(ServerPlayer player) {
        //? if >=26.1 {
        return player.level();
        //?} else {
        /*return player.serverLevel();
        *///?}
    }

    private static boolean hurtEntity(ServerLevel level, LivingEntity target, DamageSource source, float amount) {
        //? if >=26.1 {
        return target.hurtServer(level, source, amount);
        //?} else {
        /*return target.hurt(source, amount);
        *///?}
    }

    private static float clampInput(float v) {
        if (!Float.isFinite(v)) {
            return 0.0f;
        }
        return Math.max(-1.0f, Math.min(1.0f, v));
    }
}
