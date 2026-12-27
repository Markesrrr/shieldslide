package dev.shieldslide.mixin;

import dev.shieldslide.client.ClientSurfTracker;
import dev.shieldslide.core.SurfState;
import net.minecraft.client.model.HumanoidModel;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
//? if >=26.1 {
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
//?} else {
/*import net.minecraft.client.model.PlayerModel;
import net.minecraft.world.entity.LivingEntity;
*///?}

@Mixin(PlayerModel.class)
public abstract class PlayerModelSurfMixin {
    //? if >=26.1 {
    @Inject(method = "setupAnim(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;)V", at = @At("TAIL"))
    private void shieldslide$applySurfPose(AvatarRenderState state, CallbackInfo ci) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(state.id);
        if (snap == null || !snap.isActive()) {
            return;
        }
        applyPose((HumanoidModel<?>) (Object) this, snap, state.ageInTicks);
    }
    //?} else {
    /*@Inject(method = "setupAnim(Lnet/minecraft/world/entity/LivingEntity;FFFFF)V", at = @At("TAIL"))
    private void shieldslide$applySurfPose(
            LivingEntity entity,
            float limbSwing,
            float limbSwingAmount,
            float ageInTicks,
            float netHeadYaw,
            float headPitch,
            CallbackInfo ci
    ) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(entity.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        PlayerModel<?> self = (PlayerModel<?>) (Object) this;
        applyPose(self, snap, ageInTicks);
        self.hat.copyFrom(self.head);
        self.jacket.copyFrom(self.body);
        self.leftSleeve.copyFrom(self.leftArm);
        self.rightSleeve.copyFrom(self.rightArm);
        self.leftPants.copyFrom(self.leftLeg);
        self.rightPants.copyFrom(self.rightLeg);
    }
    *///?}

    private static void applyPose(HumanoidModel<?> model, ClientSurfTracker.SurfSnapshot snap, float ageInTicks) {
        float pt = ageInTicks - (float) Math.floor(ageInTicks);
        float turn = snap.lerpSignedCarve(pt);
        float speed = snap.lerpSpeed(pt);
        float fwd = snap.lerpForward(pt);
        float speedNorm = Math.min(1.0f, speed / 1.25f);
        float tuck = Math.max(0.0f, fwd) * 0.45f + speedNorm * 0.55f;
        float brake = Math.max(0.0f, -fwd);
        float squash = snap.lerpLandSquash(pt);
        boolean air = snap.state == SurfState.AIRBORNE_SURF && snap.airTicks >= 3;
        boolean spinning = snap.spinTicks > 0;

        // Rhythmic terrain suspension bounce + organic balance sway
        float bounce = air
                ? (float) Math.sin(ageInTicks * 0.35f) * 0.05f
                : (float) Math.sin(ageInTicks * (0.45f + speedNorm * 0.55f)) * (0.06f + 0.05f * speedNorm);
        float sway = (float) Math.sin(ageInTicks * 0.32f) * 0.07f;
        float sway2 = (float) Math.cos(ageInTicks * 0.26f) * 0.055f;

        // Anatomically locked torso (sideways snowboarder stance twisting deeper into carves)
        float bodyYRot = 0.72f - turn * 0.30f + brake * 0.38f;
        float bodyXRot = 0.20f + tuck * 0.24f + squash * 0.18f - brake * 0.24f + (air ? 0.08f : 0.0f);
        float bodyZRot = -turn * 0.22f;
        float bodyY = 1.6f + tuck * 1.15f + squash * 1.45f + Math.abs(turn) * 0.45f + (air ? -0.5f : bounce * 3.2f);

        model.body.x = 0.0f;
        model.body.y = bodyY;
        model.body.z = 0.0f;
        model.body.yRot = bodyYRot;
        model.body.xRot = bodyXRot;
        model.body.zRot = bodyZRot;

        // Head locked to top of torso, actively looking down the slope and into the turn
        model.head.x = 0.0f;
        model.head.y = bodyY;
        model.head.z = 0.0f;
        model.head.yRot = -turn * 0.32f;
        model.head.zRot = -turn * 0.14f;
        float targetHeadX = model.head.xRot * 0.35f - tuck * 0.12f;
        model.head.xRot = Math.max(-0.35f, Math.min(0.28f, targetHeadX));

        // Lock shoulder pivots EXACTLY to the rotated torso corners (zero detached shoulders!)
        float cosY = (float) Math.cos(bodyYRot);
        float sinY = (float) Math.sin(bodyYRot);
        float sinZ = (float) Math.sin(bodyZRot);
        float cosX = (float) Math.cos(bodyXRot);
        float sinX = (float) Math.sin(bodyXRot);

        model.rightArm.x = -5.0f * cosY;
        model.rightArm.z = 5.0f * sinY;
        model.rightArm.y = bodyY + 2.0f - 5.0f * sinZ;

        model.leftArm.x = 5.0f * cosY;
        model.leftArm.z = -5.0f * sinY;
        model.leftArm.y = bodyY + 2.0f + 5.0f * sinZ;

        // Expressive snowboarder lead-arm (left, forward) & counterbalance arm (right, back)
        model.rightArm.zRot = 0.94f - turn * 0.34f + (air ? 0.36f : 0.0f) + sway - (spinning ? 0.56f : 0.0f);
        model.rightArm.xRot = -0.34f - turn * 0.28f - tuck * 0.22f + sway2;
        model.rightArm.yRot = bodyYRot * 0.55f - turn * 0.20f;

        model.leftArm.zRot = -0.88f - turn * 0.34f - (air ? 0.36f : 0.0f) + sway + (spinning ? 0.56f : 0.0f);
        model.leftArm.xRot = 0.32f - turn * 0.28f + tuck * 0.24f - sway2;
        model.leftArm.yRot = bodyYRot * 0.55f - turn * 0.20f;

        // Lock hip pivots EXACTLY to bottom of tilted torso (zero waist gap!)
        float hipCx = 12.0f * sinX * sinY;
        float hipCz = 12.0f * sinX * cosY;
        float hipCy = bodyY + 12.0f * cosX;

        model.rightLeg.x = hipCx - 2.0f * cosY;
        model.rightLeg.z = hipCz + 2.0f * sinY;
        model.rightLeg.y = hipCy;

        model.leftLeg.x = hipCx + 2.0f * cosY;
        model.leftLeg.z = hipCz - 2.0f * sinY;
        model.leftLeg.y = hipCy;

        // Wide athletic snowboard stance aligned with torso, bending cleanly with tuck & squash
        float kneeBend = 0.18f + tuck * 0.20f + squash * 0.26f + bounce * 0.5f;
        model.rightLeg.yRot = bodyYRot * 0.85f;
        model.rightLeg.xRot = kneeBend + (air ? -0.18f : 0.0f) + turn * 0.08f;
        model.rightLeg.zRot = 0.18f - turn * 0.10f;

        model.leftLeg.yRot = bodyYRot * 0.85f;
        model.leftLeg.xRot = -kneeBend * 0.85f + (air ? -0.22f : 0.0f) + turn * 0.08f;
        model.leftLeg.zRot = -0.18f - turn * 0.10f;
    }
}
