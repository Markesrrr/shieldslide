package dev.shieldslide.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.shieldslide.ShieldSlide;
import dev.shieldslide.config.ShieldSlideConfig;
import dev.shieldslide.core.ShieldDetector;
import dev.shieldslide.core.SurfPhysicsMath;
import dev.shieldslide.core.SurfState;
import dev.shieldslide.core.SurfWorldSampler;
import dev.shieldslide.core.SurfaceCategory;
import dev.shieldslide.item.ShieldSlideComponents;
import dev.shieldslide.network.C2S_SurfActionPayload;
import dev.shieldslide.network.S2C_SurfEffectPayload;
import dev.shieldslide.network.S2C_SurfStatePayload;
import dev.shieldslide.sound.VanillaSurfFoley;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

public final class ShieldSlideClient {
    public static final String SURF_KEY_TRANSLATION = "key.shieldslide.surf";
    public static final String KEY_CATEGORY_TRANSLATION = "key.categories.shieldslide";

    //? if fabric && >=26.1 {
    public static final KeyMapping.Category KEY_CATEGORY = KeyMapping.Category.register(ShieldSlide.id("general"));
    //?}
    //? if neoforge && >=26.1 {
    /*public static final KeyMapping.Category KEY_CATEGORY = new KeyMapping.Category(ShieldSlide.id("general"));
    *///?}

    private static boolean prevUseDown = false;
    private static boolean prevShiftDown = false;
    private static boolean prevJumpDown = false;
    private static int surfGraceTicks = 0;

    private ShieldSlideClient() {
    }

    public static KeyMapping createSurfKeyMapping() {
        //? if >=26.4 {
        InputConstants.Type keyType = InputConstants.Type.KEYBOARD;
        //?} else {
        /*InputConstants.Type keyType = InputConstants.Type.KEYSYM;
        *///?}
        //? if >=26.1 {
        return new KeyMapping(SURF_KEY_TRANSLATION, keyType, InputConstants.UNKNOWN.getValue(), KEY_CATEGORY);
        //?} else {
        /*return new KeyMapping(SURF_KEY_TRANSLATION, keyType, InputConstants.UNKNOWN.getValue(), KEY_CATEGORY_TRANSLATION);
        *///?}
    }

    public static void handleClientTick(
            Minecraft mc,
            KeyMapping surfKey,
            Consumer<C2S_SurfActionPayload> sender
    ) {
        ClientSurfTracker.tick();
        if (mc.level == null || mc.player == null) {
            ClientSurfTracker.clear();
            SurfLoopAudioController.stopAll();
            prevUseDown = false;
            prevShiftDown = false;
            prevJumpDown = false;
            surfGraceTicks = 0;
            return;
        }
        Player player = mc.player;
        //? if >=26.4 {
        boolean hasScreen = mc.gui.screen() != null;
        //?} else {
        /*boolean hasScreen = mc.screen != null;
        *///?}
        if (hasScreen) {
            SurfLoopAudioController.update(mc, null);
            return;
        }

        boolean useDown = mc.options.keyUse.isDown();
        boolean shiftDown = mc.options.keyShift.isDown();
        boolean jumpDown = mc.options.keyJump.isDown();
        float fwd = (mc.options.keyUp.isDown() ? 1.0f : 0.0f) - (mc.options.keyDown.isDown() ? 1.0f : 0.0f);
        float strafe = (mc.options.keyRight.isDown() ? 1.0f : 0.0f) - (mc.options.keyLeft.isDown() ? 1.0f : 0.0f);
        float yaw = player.getYRot();

        ClientSurfTracker.SurfSnapshot localSnap = ClientSurfTracker.get(player.getId());
        boolean surfing = localSnap != null && localSnap.isActive();

        // Optional single-key toggle (works anywhere, even standing on a snowy slope!)
        while (surfKey != null && surfKey.consumeClick()) {
            if (surfing) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_STOP_SURF, fwd, strafe, yaw));
            } else {
                InteractionHand hand = ShieldDetector.findShieldHand(player, ShieldSlide.config());
                if (hand != null) {
                    ItemStack st = player.getItemInHand(hand);
                    int wt = ShieldSlideComponents.getWaxTicks(st);
                    ClientSurfTracker.startLocalOptimistic(player.getId(), hand == InteractionHand.OFF_HAND, wt > 0, wt);
                    sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_START_SURF, fwd, strafe, yaw));
                    surfGraceTicks = 10;
                    surfing = true;
                    localSnap = ClientSurfTracker.get(player.getId());
                }
            }
        }

        if (!surfing) {
            surfGraceTicks = 0;
            SurfLoopAudioController.stopAll();
            // Method A (BotW feel): Airborne + holding shield + Shift + Right-Click edge
            boolean airborne = !player.onGround() && !player.isInWater();
            if (airborne && shiftDown && useDown && (!prevUseDown || !prevShiftDown)) {
                InteractionHand hand = ShieldDetector.findShieldHand(player, ShieldSlide.config());
                if (hand != null) {
                    ItemStack st = player.getItemInHand(hand);
                    int wt = ShieldSlideComponents.getWaxTicks(st);
                    ClientSurfTracker.startLocalOptimistic(player.getId(), hand == InteractionHand.OFF_HAND, wt > 0, wt);
                    sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_START_SURF, fwd, strafe, yaw));
                    surfGraceTicks = 10;
                }
            }
        } else {
            if (surfGraceTicks > 0) {
                surfGraceTicks--;
            } else if (shiftDown && !prevShiftDown) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_STOP_SURF, fwd, strafe, yaw));
            }
            if (jumpDown && !prevJumpDown) {
                SurfWorldSampler.GroundSample jSample = SurfWorldSampler.sample(mc.level, player, localSnap.simVx, localSnap.simVz);
                if (player.onGround() || jSample.onSlope() || jSample.inPowderSnow() || jSample.overWater()) {
                    localSnap.jumpGraceTicks = 8;
                    player.setDeltaMovement(localSnap.simVx, SurfPhysicsMath.RAMP_JUMP_VY, localSnap.simVz);
                }
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_RAMP_JUMP, fwd, strafe, yaw));
            }
            while (mc.options.keyAttack.consumeClick()) {
                if (localSnap.spinCooldownTicks <= 0 && localSnap.spinImpulseCooldown <= 0) {
                    localSnap.spinImpulseCooldown = 16;
                    double rad = Math.toRadians(yaw);
                    double dirX = -Math.sin(rad);
                    double dirZ = Math.cos(rad);
                    double curSpd = Math.hypot(localSnap.simVx, localSnap.simVz);
                    double boostSpd = Math.min(ShieldSlide.config().maxSpeedBlocksPerTick, Math.max(curSpd, 0.44) + SurfPhysicsMath.SPIN_BOOST_IMPULSE);
                    localSnap.simVx = dirX * boostSpd;
                    localSnap.simVz = dirZ * boostSpd;
                }
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_SPIN_BOOST, fwd, strafe, yaw));
            }
            // Buttery client-side sled physics prediction (eliminates server rubberbanding!)
            applyLocalSurfPhysics(mc, player, localSnap, fwd, strafe, yaw);
            sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_INPUT_TICK, fwd, strafe, yaw));
            SurfLoopAudioController.update(mc, localSnap);
        }

        // Spawn particles for all nearby surfing players
        for (Player p : mc.level.players()) {
            ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(p.getId());
            if (snap != null && snap.isActive()) {
                SurfParticleSpawner.spawnForPlayer(mc, p, snap);
            }
        }

        prevUseDown = useDown;
        prevShiftDown = shiftDown;
        prevJumpDown = jumpDown;
    }

    private static void applyLocalSurfPhysics(
            Minecraft mc,
            Player player,
            ClientSurfTracker.SurfSnapshot snap,
            float fwd,
            float strafe,
            float yaw
    ) {
        ShieldSlideConfig cfg = ShieldSlide.config();
        Vec3 dm = player.getDeltaMovement();
        if (!snap.simInitialized) {
            double h = Math.hypot(dm.x, dm.z);
            if (h > 0.08) {
                snap.simVx = dm.x;
                snap.simVz = dm.z;
            } else {
                double rad = Math.toRadians(yaw);
                snap.simVx = -Math.sin(rad) * 0.38;
                snap.simVz = Math.cos(rad) * 0.38;
            }
            snap.simInitialized = true;
        } else if (player.horizontalCollision) {
            // Deflect smoothly along banked walls instead of sticking or tunneling
            snap.simVx = snap.simVx * 0.35 + dm.x * 0.65;
            snap.simVz = snap.simVz * 0.35 + dm.z * 0.65;
        }

        SurfWorldSampler.GroundSample sample = SurfWorldSampler.sample(mc.level, player, snap.simVx, snap.simVz);
        SurfaceCategory cat = sample.category();
        boolean wetRain = player.onGround() && mc.level.isRainingAt(player.blockPosition());

        SurfPhysicsMath.PhysicsStepResult step = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                snap.simVx, snap.simVz, yaw, strafe,
                cat, sample.onSlope(), sample.uphillStep(),
                snap.waxed, wetRain,
                cfg.maxSpeedBlocksPerTick, cfg.waxFrictionMultiplier,
                fwd, sample.slopeDrop()
        ));
        snap.simVx = step.newVx();
        snap.simVz = step.newVz();

        double newVy = dm.y;
        if (sample.inPowderSnow()) {
            if (player.getY() < sample.powderTopY()) {
                player.setPos(player.getX(), sample.powderTopY(), player.getZ());
            }
            newVy = Math.max(0.0, newVy);
            player.resetFallDistance();
        } else if (cat == SurfaceCategory.WATER && cfg.enableHydroplaning) {
            if (player.getY() < sample.waterTopY()) {
                newVy = Math.max(0.11, newVy);
            } else {
                newVy = Math.min(newVy, 0.03);
            }
            player.resetFallDistance();
        } else if (snap.jumpGraceTicks == 0
                && sample.gentleStepDown()
                && (player.onGround() || (newVy <= 0.08 && newVy > -0.65))) {
            double hug = -Math.min(0.62, 0.24 + sample.slopeDrop() * 0.24);
            newVy = Math.min(newVy, hug);
        }

        if (sample.onSlope()
                || cat == SurfaceCategory.SNOW
                || cat == SurfaceCategory.ICE
                || cat == SurfaceCategory.BRITTLE_ICE) {
            player.resetFallDistance();
        }

        player.setDeltaMovement(snap.simVx, newVy, snap.simVz);

        // Smooth local visual feedback at client framerate
        snap.strafeInput = strafe;
        snap.forwardInput = fwd;
        snap.speed = (float) step.speed();
        snap.smoothSpeed += (snap.speed - snap.smoothSpeed) * 0.40f;
        snap.carving = step.carving();
        snap.carveRoll = step.carveRollDeg();
        snap.smoothCarveRoll += (snap.carveRoll - snap.smoothCarveRoll) * 0.35f;
        float targetPitch = (float) SurfPhysicsMath.clamp(sample.slopeDrop() * 20.0, -14.0, 28.0);
        snap.slopePitch = targetPitch;
        snap.smoothSlopePitch += (targetPitch - snap.smoothSlopePitch) * 0.28f;
        snap.surface = cat;
        boolean grounded = player.onGround() || sample.inPowderSnow() || cat == SurfaceCategory.WATER;
        if (grounded && snap.wasAirborne && snap.airTicks >= 4) {
            snap.landSquash = Math.min(1.0f, 0.55f + snap.airTicks * 0.05f);
        }
        snap.wasAirborne = !grounded;
        snap.airTicks = grounded ? 0 : (snap.airTicks + 1);
        if (snap.state != SurfState.MOUNTING) {
            snap.state = grounded ? SurfState.SURFING : SurfState.AIRBORNE_SURF;
        }
    }

    public static void handleStatePayload(S2C_SurfStatePayload payload) {
        ClientSurfTracker.update(payload);
    }

    public static void handleEffectPayload(S2C_SurfEffectPayload payload) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            return;
        }
        float vol = ShieldSlide.config().soundVolume;
        if (vol <= 0.001f) {
            return;
        }
        double x = payload.x();
        double y = payload.y();
        double z = payload.z();
        switch (payload.effectOrdinal()) {
            case S2C_SurfEffectPayload.EFFECT_MOUNT -> {
                playLocal(mc, x, y, z, VanillaSurfFoley.shieldBlock(), 0.85f * vol, 1.22f);
                playLocal(mc, x, y, z, VanillaSurfFoley.snowStep(), 0.45f * vol, 1.15f);
            }
            case S2C_SurfEffectPayload.EFFECT_DISMOUNT -> {
                playLocal(mc, x, y, z, VanillaSurfFoley.shieldBlock(), 0.45f * vol, 0.78f);
                playLocal(mc, x, y, z, VanillaSurfFoley.snowStep(), 0.40f * vol, 0.90f);
            }
            case S2C_SurfEffectPayload.EFFECT_SPIN_BOOST -> {
                playLocal(mc, x, y, z, VanillaSurfFoley.sweep(), 0.85f * vol, 0.90f);
                playLocal(mc, x, y, z, VanillaSurfFoley.riptide(), 0.55f * vol, 1.32f);
            }
            case S2C_SurfEffectPayload.EFFECT_MOB_BOWL -> {
                float pBoost = Math.min(0.25f, payload.intensity() * 0.16f);
                playLocal(mc, x, y, z, VanillaSurfFoley.shieldBlock(), 0.95f * vol, 0.86f + pBoost);
                playLocal(mc, x, y, z, VanillaSurfFoley.knockback(), 0.80f * vol, 1.05f + pBoost);
            }
            case S2C_SurfEffectPayload.EFFECT_BRAKE_TOSS -> {
                playLocal(mc, x, y, z, VanillaSurfFoley.honeySlide(), 0.75f * vol, 0.95f);
                playLocal(mc, x, y, z, VanillaSurfFoley.shieldBlock(), 0.55f * vol, 0.68f);
            }
            case S2C_SurfEffectPayload.EFFECT_SLOPE_CUSHION -> {
                playLocal(mc, x, y, z, VanillaSurfFoley.powderSnowFall(), 0.75f * vol, 1.05f);
                playLocal(mc, x, y, z, VanillaSurfFoley.snowBreak(), 0.40f * vol, 1.15f);
            }
            case S2C_SurfEffectPayload.EFFECT_WAX_EXPIRED ->
                playLocal(mc, x, y, z, VanillaSurfFoley.waxOn(), 0.55f * vol, 0.72f);
            default -> {
            }
        }
    }

    private static void playLocal(Minecraft mc, double x, double y, double z, SoundEvent sound, float gain, float pitch) {
        if (sound != null) {
            mc.level.playLocalSound(x, y, z, sound, SoundSource.PLAYERS, gain, pitch, false);
        }
    }

    public static void appendWaxTooltip(ItemStack stack, List<Component> lines) {
        int ticks = ShieldSlideComponents.getWaxTicks(stack);
        if (ticks <= 0) {
            return;
        }
        int seconds = Math.max(1, (ticks + 19) / 20);
        lines.add(Component.translatable("tooltip.shieldslide.waxed", seconds).withStyle(ChatFormatting.GOLD));
    }

    public static void onDisconnect() {
        ClientSurfTracker.clear();
        SurfLoopAudioController.stopAll();
        prevUseDown = false;
        prevShiftDown = false;
        prevJumpDown = false;
        surfGraceTicks = 0;
    }

    public static float getLocalCarveRoll() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || !ShieldSlide.config().enableCameraRoll) {
            return 0.0f;
        }
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(mc.player.getId());
        return snap != null && snap.isActive() ? snap.interpolatedCarveRoll() : 0.0f;
    }

    public static float getLocalFovBoostRatio() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || !ShieldSlide.config().enableDynamicFov) {
            return 0.0f;
        }
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(mc.player.getId());
        if (snap == null || !snap.isActive()) {
            return 0.0f;
        }
        float norm = Math.max(0.0f, Math.min(1.0f, (snap.smoothSpeed - 0.30f) / 1.15f));
        return norm * 0.14f; // ~+10 deg at default FOV 70
    }
}
