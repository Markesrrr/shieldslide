package dev.shieldslide.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.ShieldDetector;
import dev.shieldslide.item.ShieldSlideComponents;
import dev.shieldslide.network.C2S_SurfActionPayload;
import dev.shieldslide.network.S2C_SurfEffectPayload;
import dev.shieldslide.network.S2C_SurfStatePayload;
import dev.shieldslide.sound.ShieldSlideSounds;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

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

        // Optional single-key toggle
        while (surfKey != null && surfKey.consumeClick()) {
            if (surfing) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_STOP_SURF, fwd, strafe, yaw));
            } else if (ShieldDetector.findShieldHand(player, ShieldSlide.config()) != null) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_START_SURF, fwd, strafe, yaw));
                surfGraceTicks = 8;
            }
        }

        if (!surfing) {
            surfGraceTicks = 0;
            SurfLoopAudioController.stopAll();
            // Method A (Default BotW feel): Airborne + holding shield + Shift + Right-Click edge
            boolean airborne = !player.onGround() && !player.isInWater();
            if (airborne && shiftDown && useDown && !prevUseDown
                    && ShieldDetector.findShieldHand(player, ShieldSlide.config()) != null) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_START_SURF, fwd, strafe, yaw));
                surfGraceTicks = 8;
            }
        } else {
            if (surfGraceTicks > 0) {
                surfGraceTicks--;
            } else if (shiftDown && !prevShiftDown) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_STOP_SURF, fwd, strafe, yaw));
            }
            if (jumpDown && !prevJumpDown) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_RAMP_JUMP, fwd, strafe, yaw));
            }
            while (mc.options.keyAttack.consumeClick()) {
                sender.accept(new C2S_SurfActionPayload(C2S_SurfActionPayload.ACTION_SPIN_BOOST, fwd, strafe, yaw));
            }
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
        SoundEvent sound = null;
        float pitch = 1.0f;
        float gain = 0.85f;
        switch (payload.effectOrdinal()) {
            case S2C_SurfEffectPayload.EFFECT_MOUNT -> {
                sound = ShieldSlideSounds.MOUNT_CLACK;
                pitch = 1.05f;
                gain = 0.90f;
            }
            case S2C_SurfEffectPayload.EFFECT_DISMOUNT -> {
                sound = ShieldSlideSounds.DISMOUNT;
                pitch = 0.95f;
                gain = 0.70f;
            }
            case S2C_SurfEffectPayload.EFFECT_SPIN_BOOST -> {
                sound = ShieldSlideSounds.SPIN_BOOST;
                pitch = 1.0f;
                gain = 0.95f;
            }
            case S2C_SurfEffectPayload.EFFECT_MOB_BOWL -> {
                sound = ShieldSlideSounds.MOB_BOWL;
                pitch = 0.92f + Math.min(0.3f, payload.intensity() * 0.2f);
                gain = 0.95f;
            }
            case S2C_SurfEffectPayload.EFFECT_BRAKE_TOSS -> {
                sound = ShieldSlideSounds.BRAKE_STOP;
                pitch = 0.85f;
                gain = 0.85f;
            }
            case S2C_SurfEffectPayload.EFFECT_SLOPE_CUSHION -> {
                sound = ShieldSlideSounds.CARVE_SNOW;
                pitch = 1.25f;
                gain = 0.75f;
            }
            case S2C_SurfEffectPayload.EFFECT_WAX_EXPIRED -> {
                sound = ShieldSlideSounds.WAX_APPLY;
                pitch = 0.68f;
                gain = 0.60f;
            }
            default -> {
            }
        }
        if (sound != null) {
            mc.level.playLocalSound(
                    payload.x(),
                    payload.y(),
                    payload.z(),
                    sound,
                    SoundSource.PLAYERS,
                    gain * vol,
                    pitch,
                    false
            );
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
