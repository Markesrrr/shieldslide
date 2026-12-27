package dev.shieldslide.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.shieldslide.client.ClientSurfTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
//? if >=26.4 {
import net.minecraft.client.renderer.FirstPersonHandsAndItemsRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.state.level.FirstPersonHandsAndItemsRenderState;
import net.minecraft.client.renderer.state.level.PlayerRenderState;
//?} else if >=26.1 {
/*import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
*///?} else {
/*import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
*///?}

//? if >=26.4 {
@Mixin(FirstPersonHandsAndItemsRenderer.class)
public abstract class FirstPersonSurfHandMixin {
    @Inject(method = "submitArmWithItem", at = @At("HEAD"), cancellable = true)
    private void shieldslide$hideFirstPersonSurfShield(
            PlayerRenderState playerState,
            FirstPersonHandsAndItemsRenderState handsState,
            float partialTick,
            float xRot,
            InteractionHand hand,
            float attackProgress,
            ItemStack itemStack,
            float equipProgress,
            PoseStack poseStack,
            SubmitNodeCollector collector,
            int packedLight,
            CallbackInfo ci
    ) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null) {
            return;
        }
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(mc.player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        InteractionHand surfHand = snap.offhand ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND;
        if (hand == surfHand) {
            ci.cancel();
        }
    }
}
//?} else if >=26.1 {
/*@Mixin(ItemInHandRenderer.class)
public abstract class FirstPersonSurfHandMixin {
    @Inject(method = "renderArmWithItem", at = @At("HEAD"), cancellable = true)
    private void shieldslide$hideFirstPersonSurfShield(
            AbstractClientPlayer player,
            float partialTick,
            float xRot,
            InteractionHand hand,
            float swingProgress,
            ItemStack stack,
            float equippedProgress,
            PoseStack poseStack,
            SubmitNodeCollector collector,
            int packedLight,
            CallbackInfo ci
    ) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        InteractionHand surfHand = snap.offhand ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND;
        if (hand == surfHand) {
            ci.cancel();
        }
    }
}
*///?} else {
/*@Mixin(ItemInHandRenderer.class)
public abstract class FirstPersonSurfHandMixin {
    @Inject(method = "renderArmWithItem", at = @At("HEAD"), cancellable = true)
    private void shieldslide$hideFirstPersonSurfShield(
            AbstractClientPlayer player,
            float partialTick,
            float xRot,
            InteractionHand hand,
            float swingProgress,
            ItemStack stack,
            float equippedProgress,
            PoseStack poseStack,
            MultiBufferSource buffer,
            int packedLight,
            CallbackInfo ci
    ) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        InteractionHand surfHand = snap.offhand ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND;
        if (hand == surfHand) {
            ci.cancel();
        }
    }
}
*///?}
