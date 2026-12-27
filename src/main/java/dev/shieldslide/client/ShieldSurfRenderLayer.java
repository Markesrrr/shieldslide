package dev.shieldslide.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.shieldslide.core.SurfaceCategory;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
//? if >=26.1 {
import net.minecraft.client.Minecraft;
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
*///?}

//? if >=26.1 {
public final class ShieldSurfRenderLayer extends RenderLayer<AvatarRenderState, PlayerModel> {
    private final ItemStackRenderState surfShieldState = new ItemStackRenderState();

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
        HumanoidArm surfArm = snap.offhand ? state.mainArm.getOpposite() : state.mainArm;
        ItemStack shieldStack = surfArm == HumanoidArm.LEFT ? state.leftHandItemStack : state.rightHandItemStack;
        if (shieldStack == null || shieldStack.isEmpty()) {
            shieldStack = surfArm == HumanoidArm.LEFT ? state.rightHandItemStack : state.leftHandItemStack;
        }
        if (shieldStack == null || shieldStack.isEmpty()) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        mc.getItemModelResolver().updateForTopItem(
                surfShieldState,
                shieldStack,
                ItemDisplayContext.FIXED,
                mc.level,
                null,
                state.id
        );
        if (surfShieldState.isEmpty()) {
            return;
        }
        // Centered flat horizontal shield directly under both boots (ZERO leg clipping!)
        float pt = state.ageInTicks - (float) Math.floor(state.ageInTicks);
        float mountFlip = snap.lerpMountFlip(pt);
        float speed = snap.lerpSpeed(pt);
        boolean rough = snap.surface == SurfaceCategory.HARD
                || snap.surface == SurfaceCategory.ICE
                || snap.surface == SurfaceCategory.BRITTLE_ICE;
        float chatter = (rough && speed > 0.35f)
                ? (float) Math.sin(state.ageInTicks * 2.1f) * 0.006f
                : 0.0f;
        float carveTilt = -snap.lerpSignedCarve(pt) * 6.0f;
        poseStack.pushPose();
        poseStack.translate(0.0, 1.56 + chatter, 0.0);
        //? if >=26.4 {
        poseStack.rotateDegrees(Axis.XP, mountFlip);
        poseStack.rotateDegrees(Axis.ZP, carveTilt);
        //?} else {
        /*poseStack.mulPose(Axis.XP.rotationDegrees(mountFlip));
        poseStack.mulPose(Axis.ZP.rotationDegrees(carveTilt));
        *///?}
        poseStack.scale(1.95f, 1.95f, 1.75f);
        surfShieldState.submit(poseStack, collector, packedLight, OverlayTexture.NO_OVERLAY, state.outlineColor);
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
        float mountFlip = snap.lerpMountFlip(partialTick);
        float speed = snap.lerpSpeed(partialTick);
        boolean rough = snap.surface == SurfaceCategory.HARD
                || snap.surface == SurfaceCategory.ICE
                || snap.surface == SurfaceCategory.BRITTLE_ICE;
        float chatter = (rough && speed > 0.35f)
                ? (float) Math.sin(ageInTicks * 2.1f) * 0.006f
                : 0.0f;
        poseStack.pushPose();
        poseStack.translate(0.0, 1.56 + chatter, 0.0);
        poseStack.mulPose(Axis.XP.rotationDegrees(mountFlip));
        poseStack.mulPose(Axis.ZP.rotationDegrees(-snap.lerpSignedCarve(partialTick) * 6.0f));
        poseStack.scale(1.95f, 1.95f, 1.75f);
        itemInHandRenderer.renderItem(
                player,
                shieldStack,
                ItemDisplayContext.FIXED,
                false,
                poseStack,
                buffer,
                packedLight
        );
        poseStack.popPose();
    }
}
*///?}
