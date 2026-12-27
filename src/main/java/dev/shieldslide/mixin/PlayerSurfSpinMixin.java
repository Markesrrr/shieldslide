package dev.shieldslide.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.shieldslide.client.ClientSurfTracker;
import dev.shieldslide.core.SurfState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
//? if >=26.1 {
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
//?} else {
/*import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
*///?}

//? if >=26.1 {
@Mixin(AvatarRenderer.class)
public abstract class PlayerSurfSpinMixin {
    @Inject(method = "setupRotations(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;Lcom/mojang/blaze3d/vertex/PoseStack;FF)V", at = @At("TAIL"))
    private void shieldslide$applySurfRotations(AvatarRenderState state, PoseStack poseStack, float bodyRot, float scale, CallbackInfo ci) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(state.id);
        if (snap == null || !snap.isActive()) {
            return;
        }
        float pt = state.ageInTicks - (float) Math.floor(state.ageInTicks);
        float turn = snap.lerpSignedCarve(pt);
        float brake = Math.max(0.0f, -snap.lerpForward(pt));
        boolean air = snap.state == SurfState.AIRBORNE_SURF && snap.airTicks >= 3;
        float mountHop = snap.lerpMountHop(pt);
        float squash = snap.lerpLandSquash(pt);
        float speed = snap.lerpSpeed(pt);
        float glideBob = air ? 0.0f : (float) Math.sin(state.ageInTicks * 0.55f) * 0.015f * Math.min(1.0f, speed);
        poseStack.translate(0.0, 0.15 + mountHop - squash * 0.07f + glideBob, 0.0);
        float yawDrift = snap.lerpSpinAngle(pt) - turn * 18.0f + brake * 24.0f;
        float bankDeg = -turn * 21.0f;
        float pitchDeg = -snap.lerpSlopePitch(pt) * 0.72f + (air ? 11.0f : 0.0f) + brake * 9.0f;
        //? if >=26.4 {
        poseStack.rotateDegrees(Axis.YP, yawDrift);
        poseStack.rotateDegrees(Axis.ZP, bankDeg);
        poseStack.rotateDegrees(Axis.XP, pitchDeg);
        //?} else {
        /*poseStack.mulPose(Axis.YP.rotationDegrees(yawDrift));
        poseStack.mulPose(Axis.ZP.rotationDegrees(bankDeg));
        poseStack.mulPose(Axis.XP.rotationDegrees(pitchDeg));
        *///?}
    }
}
//?} else {
/*@Mixin(PlayerRenderer.class)
public abstract class PlayerSurfSpinMixin {
    @Inject(method = "setupRotations(Lnet/minecraft/client/player/AbstractClientPlayer;Lcom/mojang/blaze3d/vertex/PoseStack;FFFF)V", at = @At("TAIL"))
    private void shieldslide$applySurfRotations(
            AbstractClientPlayer player,
            PoseStack poseStack,
            float bob,
            float yBodyRot,
            float partialTick,
            float scale,
            CallbackInfo ci
    ) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        float turn = snap.lerpSignedCarve(partialTick);
        float brake = Math.max(0.0f, -snap.lerpForward(partialTick));
        boolean air = snap.state == SurfState.AIRBORNE_SURF && snap.airTicks >= 3;
        float mountHop = snap.lerpMountHop(partialTick);
        float squash = snap.lerpLandSquash(partialTick);
        float speed = snap.lerpSpeed(partialTick);
        float glideBob = air ? 0.0f : (float) Math.sin(bob * 0.55f) * 0.015f * Math.min(1.0f, speed);
        poseStack.translate(0.0, 0.15 + mountHop - squash * 0.07f + glideBob, 0.0);
        float yawDrift = snap.lerpSpinAngle(partialTick) - turn * 18.0f + brake * 24.0f;
        float bankDeg = -turn * 21.0f;
        float pitchDeg = -snap.lerpSlopePitch(partialTick) * 0.72f + (air ? 11.0f : 0.0f) + brake * 9.0f;
        poseStack.mulPose(Axis.YP.rotationDegrees(yawDrift));
        poseStack.mulPose(Axis.ZP.rotationDegrees(bankDeg));
        poseStack.mulPose(Axis.XP.rotationDegrees(pitchDeg));
    }
}
*///?}
