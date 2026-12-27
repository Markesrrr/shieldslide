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
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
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
    private static final int MAX_STALL_TICKS = 16;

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
        double prevX = 0.0;
        double prevZ = 0.0;
        final Map<UUID, Long> recentBowls = new HashMap<>();
        String lastDimension = "";
    }

    private final Map<UUID, SurfSession> sessions = new HashMap<>();
    private final Map<UUID, Long> lastTriggerTick = new HashMap<>();
    private final Set<UUID> fallDamageGuard = new HashSet<>();
    private final BrittleIceScheduler brittleIce = new BrittleIceScheduler();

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
        if (now - lastTriggerTick.getOrDefault(player.getUUID(), -100L) < 6L) {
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
        s.prevX = player.getX();
        s.prevZ = player.getZ();

        Vec3 delta = player.getDeltaMovement();
        double initialHoriz = Math.hypot(delta.x, delta.z);
        double rad = Math.toRadians(yaw);
        double dirX = -Math.sin(rad);
        double dirZ = Math.cos(rad);
        double launchSpeed = Math.max(initialHoriz, 0.38);
        s.vx = dirX * launchSpeed;
        s.vz = dirZ * launchSpeed;
        s.speed = launchSpeed;

        sessions.put(player.getUUID(), s);
        applyStepHeightModifier(player);
        // Do NOT force Pose.CROUCHING — keeps full sled speed & ledge transitions!
        // PlayerModelSurfMixin renders the crisp athletic surfing stance visually.
        player.resetFallDistance();

        // Discrete launch impulse only (client predicts subsequent ticks smoothly)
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
        double boostSpeed = Math.min(cfg.maxSpeedBlocksPerTick, Math.max(s.speed, 0.44) + SurfPhysicsMath.SPIN_BOOST_IMPULSE);
        s.vx = dirX * boostSpeed;
        s.vz = dirZ * boostSpeed;
        s.speed = boostSpeed;

        Vec3 dm = player.getDeltaMovement();
        player.setDeltaMovement(s.vx, Math.max(dm.y, 0.14), s.vz);
        syncPlayerMotion(player);

        ServerLevel level = getServerLevel(player);
        AABB box = player.getBoundingBox().inflate(2.4, 1.0, 2.4);
        List<LivingEntity> nearby = level.getEntitiesOfClass(LivingEntity.class, box,
                e -> e != player && e.isAlive() && (e instanceof Enemy || e.getBbHeight() <= 2.1f));
        for (LivingEntity target : nearby) {
            Vec3 away = target.position().subtract(player.position());
            double len = Math.hypot(away.x, away.z);
            double nx = len > 1e-4 ? away.x / len : dirX;
            double nz = len > 1e-4 ? away.z / len : dirZ;
            target.push(nx * 1.05, 0.42, nz * 1.05);
            syncMobMotion(target);
        }
        level.sendParticles(ParticleTypes.CLOUD, player.getX(), player.getY() + 0.35, player.getZ(), 14, 0.70, 0.1, 0.70, 0.08);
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
        player.resetFallDistance();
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

        if (player.isUsingItem() && player.getUsedItemHand() == s.hand) {
            player.stopUsingItem();
        }

        // Measure actual player motion from position delta (harmonizes with client prediction -> ZERO rubberband!)
        double dx = player.getX() - s.prevX;
        double dz = player.getZ() - s.prevZ;
        s.prevX = player.getX();
        s.prevZ = player.getZ();
        Vec3 dm = player.getDeltaMovement();
        double actualVx = Math.hypot(dx, dz) > 0.01 ? dx : dm.x;
        double actualVz = Math.hypot(dx, dz) > 0.01 ? dz : dm.z;
        double actualSpeed = Math.hypot(actualVx, actualVz);

        // Shared multi-point slope & surface sampling
        SurfWorldSampler.GroundSample sample = SurfWorldSampler.sample(level, player, actualVx, actualVz);
        SurfaceCategory category = sample.category();
        s.onSlope = sample.onSlope();

        // Reset fall distance continuously while carving snow, ice, water, or downhill slopes!
        if (sample.onSlope()
                || sample.inPowderSnow()
                || category == SurfaceCategory.SNOW
                || category == SurfaceCategory.ICE
                || category == SurfaceCategory.BRITTLE_ICE
                || category == SurfaceCategory.WATER) {
            player.resetFallDistance();
        }
        if (sample.inPowderSnow()) {
            player.setTicksFrozen(0);
        }

        // Water hydroplaning validation
        if (category == SurfaceCategory.WATER) {
            if (!cfg.enableHydroplaning || !SurfPhysicsMath.canHydroplane(actualSpeed, s.hydroplaneTicks)) {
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

        // Brake surfaces (soul sand / honey / cobweb) lock and toss player forward
        if (category == SurfaceCategory.BRAKE && player.onGround()) {
            double rad = Math.toRadians(s.inputYaw);
            double hx = actualSpeed > 0.05 ? actualVx / actualSpeed : -Math.sin(rad);
            double hz = actualSpeed > 0.05 ? actualVz / actualSpeed : Math.cos(rad);
            player.setDeltaMovement(hx * 0.36, 0.24, hz * 0.36);
            syncPlayerMotion(player);
            sendEffect(player, S2C_SurfEffectPayload.EFFECT_BRAKE_TOSS, 1.0f);
            return false;
        }

        // Anti-cheat hard speed cap ONLY if client drastically exceeds allowed cap
        double maxAllowed = cfg.maxSpeedBlocksPerTick + 0.28;
        if (actualSpeed > maxAllowed) {
            double scale = cfg.maxSpeedBlocksPerTick / actualSpeed;
            actualVx *= scale;
            actualVz *= scale;
            actualSpeed = cfg.maxSpeedBlocksPerTick;
            player.setDeltaMovement(actualVx, dm.y, actualVz);
            syncPlayerMotion(player);
        }

        s.vx = actualVx;
        s.vz = actualVz;
        s.speed = actualSpeed;
        s.surface = category;

        if (s.mountTicks == 0) {
            s.state = (player.onGround() || sample.inPowderSnow() || category == SurfaceCategory.WATER)
                    ? SurfState.SURFING
                    : SurfState.AIRBORNE_SURF;
        }

        // Compute synced visual lean & slope pitch
        boolean wetRain = player.onGround() && level.isRainingAt(player.blockPosition());
        SurfPhysicsMath.PhysicsStepResult vis = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                s.vx, s.vz, s.inputYaw, s.inputStrafe,
                category, sample.onSlope(), sample.uphillStep(),
                s.waxed, wetRain,
                cfg.maxSpeedBlocksPerTick, cfg.waxFrictionMultiplier,
                s.inputForward, sample.slopeDrop()
        ));
        s.carving = vis.carving();
        s.carveRoll = vis.carveRollDeg();
        s.slopePitch = (float) SurfPhysicsMath.clamp(sample.slopeDrop() * 20.0, -14.0, 28.0);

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

        // Subtle vanilla FOV response via transient modifier
        if (cfg.enableDynamicFov) {
            applyFovModifier(player, s.speed);
        } else {
            removeFovModifier(player);
        }

        // 26.4 Brittle Ice delayed cracking
        if (cfg.enableBrittleIceCrack && category == SurfaceCategory.BRITTLE_ICE && s.speed >= 0.25) {
            BlockPos feetPos = player.blockPosition();
            BlockPos brittlePos = level.getBlockState(feetPos).is(ShieldSlideTags.BRITTLE_ICE) ? feetPos : feetPos.below();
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

        // Auto-dismount ONLY after sustained standstill (grazing walls deflects smoothly!)
        if (s.activeTicks > 18 && s.speed < SurfPhysicsMath.DISMOUNT_SPEED_THRESHOLD) {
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
        AABB box = player.getBoundingBox().inflate(0.60, 0.30, 0.60);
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
                    (s.vx / len) * bowl.knockback() * 0.80 + sideX * 0.60 * sign,
                    0.44,
                    (s.vz / len) * bowl.knockback() * 0.80 + sideZ * 0.60 * sign
            );
            syncMobMotion(target);
            if (!player.isCreative() && bowl.durabilityCost() > 0) {
                damageShield(player, shield, s.hand, bowl.durabilityCost());
            }
            sendEffect(player, S2C_SurfEffectPayload.EFFECT_MOB_BOWL, (float) s.speed);
        }
    }

    /**
     * Used on NeoForge LivingFallEvent. Re-samples actual landing zone so snow/ice/slopes absorb falls cleanly.
     */
    public float handleNeoForgeFall(Player player, double fallDistance, float rawDamageMul) {
        if (!(player instanceof ServerPlayer serverPlayer)) {
            return rawDamageMul;
        }
        SurfSession s = sessions.get(serverPlayer.getUUID());
        if (s == null || !s.state.isActive()) {
            return rawDamageMul;
        }
        ServerLevel level = getServerLevel(serverPlayer);
        boolean cushioned = s.onSlope || SurfWorldSampler.isCushionedLanding(level, serverPlayer.blockPosition());
        ShieldSlideConfig cfg = ShieldSlide.config();
        float estimatedDamage = (float) Math.max(0.0, fallDistance - 3.0) * rawDamageMul;
        SurfPhysicsMath.FallCushionResult cushion = SurfPhysicsMath.computeSlopeFall(
                fallDistance, estimatedDamage, cushioned, true, cfg.slopeFallReduction, cfg.flatFallReduction);
        if (cushion.kineticHorizontalBoost() > 0.0) {
            applyKineticSurge(serverPlayer, s, cushion.kineticHorizontalBoost(), cfg.maxSpeedBlocksPerTick);
        }
        float outMul = rawDamageMul * cushion.damageMultiplier();
        if (estimatedDamage * cushion.damageMultiplier() < 1.0f) {
            serverPlayer.resetFallDistance();
            return 0.0f;
        }
        return outMul;
    }

    /**
     * Used on Fabric ServerLivingEntityEvents.ALLOW_DAMAGE. Cancels cushioned slope/snow/ice falls cleanly.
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
            if (amount >= 3.0f) {
                stopSurf(player, true);
            }
            return true;
        }
        boolean cushioned = s.onSlope || SurfWorldSampler.isCushionedLanding(level, player.blockPosition());
        ShieldSlideConfig cfg = ShieldSlide.config();
        double fallDist = Math.max(player.fallDistance, amount + 3.0);
        SurfPhysicsMath.FallCushionResult cushion = SurfPhysicsMath.computeSlopeFall(
                fallDist, amount, cushioned, true, cfg.slopeFallReduction, cfg.flatFallReduction);
        if (cushion.kineticHorizontalBoost() > 0.0) {
            applyKineticSurge(player, s, cushion.kineticHorizontalBoost(), cfg.maxSpeedBlocksPerTick);
        }
        float reduced = amount * cushion.damageMultiplier();
        if (reduced < 1.0f) {
            player.resetFallDistance();
            return false;
        }
        if (reduced < amount) {
            fallDamageGuard.add(player.getUUID());
            try {
                hurtEntity(level, player, source, reduced);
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

    private static void applyStepHeightModifier(ServerPlayer player) {
        AttributeInstance attr = player.getAttribute(Attributes.STEP_HEIGHT);
        if (attr != null) {
            attr.addOrUpdateTransientModifier(new AttributeModifier(
                    STEP_HEIGHT_MOD_ID, 0.65, AttributeModifier.Operation.ADD_VALUE));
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
