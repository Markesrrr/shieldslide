//? if fabric {
package dev.shieldslide.platform;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.client.ShieldSlideClient;
import dev.shieldslide.client.ShieldSlideHud;
import dev.shieldslide.client.ShieldSurfRenderLayer;
import dev.shieldslide.network.S2C_SurfEffectPayload;
import dev.shieldslide.network.S2C_SurfStatePayload;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.item.v1.ItemTooltipCallback;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.KeyMapping;
//? if >=26.1 {
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.LivingEntityRenderLayerRegistrationCallback;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
//?} else {
/*import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.fabricmc.fabric.api.client.rendering.v1.LivingEntityFeatureRendererRegistrationCallback;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
*///?}

public final class ShieldSlideFabricClient implements ClientModInitializer {
    private static KeyMapping surfKey;

    @Override
    public void onInitializeClient() {
        //? if >=26.1 {
        surfKey = KeyMappingHelper.registerKeyMapping(ShieldSlideClient.createSurfKeyMapping());
        HudElementRegistry.attachElementAfter(
                VanillaHudElements.CROSSHAIR,
                ShieldSlide.id("surf_hud"),
                //? if >=26.4 {
                graphics -> ShieldSlideHud.render(graphics)
                //?} else {
                /*(graphics, deltaTracker) -> ShieldSlideHud.render(graphics)
                *///?}
        );
        LivingEntityRenderLayerRegistrationCallback.EVENT.register((entityType, renderer, helper, context) -> {
            if (renderer instanceof AvatarRenderer<?> avatarRenderer) {
                helper.register(new ShieldSurfRenderLayer(avatarRenderer));
            }
        });
        //?} else {
        /*surfKey = KeyBindingHelper.registerKeyBinding(ShieldSlideClient.createSurfKeyMapping());
        HudRenderCallback.EVENT.register((graphics, deltaTracker) -> ShieldSlideHud.render(graphics));
        LivingEntityFeatureRendererRegistrationCallback.EVENT.register((entityType, renderer, helper, context) -> {
            if (renderer instanceof PlayerRenderer playerRenderer) {
                helper.register(new ShieldSurfRenderLayer(playerRenderer, context.getItemInHandRenderer()));
            }
        });
        *///?}

        ClientPlayNetworking.registerGlobalReceiver(S2C_SurfStatePayload.TYPE, (payload, context) ->
                context.client().execute(() -> ShieldSlideClient.handleStatePayload(payload)));
        ClientPlayNetworking.registerGlobalReceiver(S2C_SurfEffectPayload.TYPE, (payload, context) ->
                context.client().execute(() -> ShieldSlideClient.handleEffectPayload(payload)));

        ClientTickEvents.END_CLIENT_TICK.register(client ->
                ShieldSlideClient.handleClientTick(client, surfKey, ClientPlayNetworking::send));

        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) ->
                client.execute(ShieldSlideClient::onDisconnect));

        ItemTooltipCallback.EVENT.register((stack, tooltipContext, tooltipFlag, lines) ->
                ShieldSlideClient.appendWaxTooltip(stack, lines));
    }
}
//?}
