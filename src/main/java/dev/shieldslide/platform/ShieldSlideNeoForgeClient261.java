//? if neoforge && >=26.1 && <26.4 {
/*package dev.shieldslide.platform;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.client.ClientSurfTracker;
import dev.shieldslide.client.ShieldSlideClient;
import dev.shieldslide.client.ShieldSlideHud;
import dev.shieldslide.client.ShieldSurfRenderLayer;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.world.entity.player.PlayerModelType;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ComputeFovModifierEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

@Mod(value = ShieldSlide.MOD_ID, dist = Dist.CLIENT)
public final class ShieldSlideNeoForgeClient261 {
    private KeyMapping surfKey;

    public ShieldSlideNeoForgeClient261(IEventBus modBus) {
        ShieldSlideNeoForge.clientStateHandler = ShieldSlideClient::handleStatePayload;
        ShieldSlideNeoForge.clientEffectHandler = ShieldSlideClient::handleEffectPayload;
        modBus.addListener(this::onRegisterKeyMappings);
        modBus.addListener(this::onRegisterGuiLayers);
        modBus.addListener(this::onAddLayers);
        NeoForge.EVENT_BUS.addListener(this::onClientTickPost);
        NeoForge.EVENT_BUS.addListener(this::onCameraAngles);
        NeoForge.EVENT_BUS.addListener(this::onComputeFov);
        NeoForge.EVENT_BUS.addListener(this::onRenderHand);
        NeoForge.EVENT_BUS.addListener(this::onItemTooltip);
        NeoForge.EVENT_BUS.addListener(this::onLoggingOut);
    }

    private void onRegisterKeyMappings(RegisterKeyMappingsEvent event) {
        event.registerCategory(ShieldSlideClient.KEY_CATEGORY);
        surfKey = ShieldSlideClient.createSurfKeyMapping();
        event.register(surfKey);
    }

    private void onRegisterGuiLayers(RegisterGuiLayersEvent event) {
        event.registerAbove(
                VanillaGuiLayers.CROSSHAIR,
                ShieldSlide.id("surf_hud"),
                (graphics, deltaTracker) -> ShieldSlideHud.render(graphics)
        );
    }

    private void onAddLayers(EntityRenderersEvent.AddLayers event) {
        for (PlayerModelType skin : event.getSkins()) {
            AvatarRenderer<AbstractClientPlayer> renderer = event.getPlayerRenderer(skin);
            if (renderer != null) {
                renderer.addLayer(new ShieldSurfRenderLayer(renderer));
            }
        }
    }

    private void onClientTickPost(ClientTickEvent.Post event) {
        if (surfKey == null) {
            return;
        }
        ShieldSlideClient.handleClientTick(Minecraft.getInstance(), surfKey, ClientPacketDistributor::sendToServer);
    }

    private void onCameraAngles(ViewportEvent.ComputeCameraAngles event) {
        float roll = ShieldSlideClient.getLocalCarveRoll();
        if (Math.abs(roll) > 0.01f) {
            event.setRoll(event.getRoll() + roll);
        }
    }

    private void onComputeFov(ComputeFovModifierEvent event) {
        float boost = ShieldSlideClient.getLocalFovBoostRatio();
        if (boost > 0.001f) {
            event.setNewFovModifier(Math.min(1.5f, event.getNewFovModifier() + boost));
        }
    }

    private void onRenderHand(RenderHandEvent event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null) {
            return;
        }
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(mc.player.getId());
        if (snap != null && snap.isActive()) {
            float rumble = (float) Math.sin((mc.player.tickCount + event.getPartialTick()) * 1.4f) * 0.012f;
            event.getPoseStack().translate(0.0, -0.32 + rumble, -0.05);
        }
    }

    private void onItemTooltip(ItemTooltipEvent event) {
        ShieldSlideClient.appendWaxTooltip(event.getItemStack(), event.getToolTip());
    }

    private void onLoggingOut(ClientPlayerNetworkEvent.LoggingOut event) {
        ShieldSlideClient.onDisconnect();
    }
}
*///?}
