package dev.shieldslide.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.shieldslide.client.ClientSurfTracker;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
//? if >=26.1 {
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.layers.PlayerItemInHandLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.item.ItemStackRenderState;
//?} else {
/*import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.layers.ItemInHandLayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
*///?}

//? if >=26.1 {
@Mixin(PlayerItemInHandLayer.class)
public abstract class HideSurfShieldInHandMixin {
    @Inject(
            method = "submitArmWithItem(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;Lnet/minecraft/client/renderer/item/ItemStackRenderState;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/entity/HumanoidArm;Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/SubmitNodeCollector;I)V",
            at = @At("HEAD"),
            cancellable = true
    )
    private void shieldslide$hideSurfShieldInHand(
            AvatarRenderState state,
            ItemStackRenderState itemState,
            ItemStack stack,
            HumanoidArm arm,
            PoseStack poseStack,
            SubmitNodeCollector collector,
            int packedLight,
            CallbackInfo ci
    ) {
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(state.id);
        if (snap == null || !snap.isActive()) {
            return;
        }
        HumanoidArm surfArm = snap.offhand ? state.mainArm.getOpposite() : state.mainArm;
        if (arm == surfArm) {
            ci.cancel();
        }
    }
}
//?} else {
/*@Mixin(ItemInHandLayer.class)
public abstract class HideSurfShieldInHandMixin {
    @Inject(
            method = "renderArmWithItem(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/item/ItemDisplayContext;Lnet/minecraft/world/entity/HumanoidArm;Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;I)V",
            at = @At("HEAD"),
            cancellable = true
    )
    private void shieldslide$hideSurfShieldInHand(
            LivingEntity entity,
            ItemStack stack,
            ItemDisplayContext displayContext,
            HumanoidArm arm,
            PoseStack poseStack,
            MultiBufferSource buffer,
            int packedLight,
            CallbackInfo ci
    ) {
        if (!(entity instanceof Player player)) {
            return;
        }
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        HumanoidArm surfArm = snap.offhand ? player.getMainArm().getOpposite() : player.getMainArm();
        if (arm == surfArm) {
            ci.cancel();
        }
    }
}
*///?}
