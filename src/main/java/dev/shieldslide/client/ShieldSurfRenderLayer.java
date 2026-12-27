package dev.shieldslide.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
//? if >=26.1 {
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
//?} else {
/*import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
*///?}

//? if >=26.1 {
public final class ShieldSurfRenderLayer extends RenderLayer<AvatarRenderState, PlayerModel> {
    public ShieldSurfRenderLayer(RenderLayerParent<AvatarRenderState, PlayerModel> parent) {
        super(parent);
    }

    @Override
    public void submit(
            PoseStack poseStack,
            SubmitNodeCollector collector,
            int packedLight,
            AvatarRenderState state,
            float yRot,
            float xRot
    ) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(state.id);
        if (snap == null || !snap.isActive()) {
            return;
        }
        ItemStackRenderState shieldState = snap.offhand ? state.leftHandItemState : state.rightHandItemState;
        if (shieldState.isEmpty()) {
            shieldState = snap.offhand ? state.rightHandItemState : state.leftHandItemState;
        }
        if (shieldState.isEmpty()) {
            return;
        }
        poseStack.pushPose();
        poseStack.translate(0.0, 1.48, 0.0);
        //? if >=26.4 {
        poseStack.rotateDegrees(Axis.YP, snap.interpolatedSpinAngle());
        poseStack.rotateDegrees(Axis.XP, 90.0f + snap.interpolatedSlopePitch());
        poseStack.rotateDegrees(Axis.ZP, snap.interpolatedCarveRoll());
        //?} else {
        /*poseStack.mulPose(Axis.YP.rotationDegrees(snap.interpolatedSpinAngle()));
        poseStack.mulPose(Axis.XP.rotationDegrees(90.0f + snap.interpolatedSlopePitch()));
        poseStack.mulPose(Axis.ZP.rotationDegrees(snap.interpolatedCarveRoll()));
        *///?}
        poseStack.scale(1.12f, 1.12f, 1.12f);
        shieldState.submit(poseStack, collector, packedLight, OverlayTexture.NO_OVERLAY, state.outlineColor);
        poseStack.popPose();
    }
}
//?} else {
/*public final class ShieldSurfRenderLayer
        extends RenderLayer<AbstractClientPlayer, PlayerModel<AbstractClientPlayer>> {
    private final ItemInHandRenderer itemInHandRenderer;

    public ShieldSurfRenderLayer(
            RenderLayerParent<AbstractClientPlayer, PlayerModel<AbstractClientPlayer>> parent,
            ItemInHandRenderer itemInHandRenderer
    ) {
        super(parent);
        this.itemInHandRenderer = itemInHandRenderer;
    }

    @Override
    public void render(
            PoseStack poseStack,
            MultiBufferSource buffer,
            int packedLight,
            AbstractClientPlayer player,
            float limbSwing,
            float limbSwingAmount,
            float partialTick,
            float ageInTicks,
            float netHeadYaw,
            float headPitch
    ) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        ItemStack shieldStack = snap.offhand ? player.getOffhandItem() : player.getMainHandItem();
        if (shieldStack.isEmpty()) {
            shieldStack = snap.offhand ? player.getMainHandItem() : player.getOffhandItem();
        }
        if (shieldStack.isEmpty()) {
            return;
        }
        poseStack.pushPose();
        poseStack.translate(0.0, 1.48, 0.0);
        poseStack.mulPose(Axis.YP.rotationDegrees(snap.interpolatedSpinAngle()));
        poseStack.mulPose(Axis.XP.rotationDegrees(90.0f + snap.interpolatedSlopePitch()));
        poseStack.mulPose(Axis.ZP.rotationDegrees(snap.interpolatedCarveRoll()));
        poseStack.scale(1.12f, 1.12f, 1.12f);
        itemInHandRenderer.renderItem(
                player,
                shieldStack,
                ItemDisplayContext.THIRD_PERSON_RIGHT_HAND,
                false,
                poseStack,
                buffer,
                packedLight
        );
        poseStack.popPose();
    }
}
*///?}
