//? if fabric {
package dev.shieldslide.platform;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.TestTrackBuilder;
import dev.shieldslide.item.ShieldSlideComponents;
import dev.shieldslide.network.C2S_SurfActionPayload;
import dev.shieldslide.network.S2C_SurfEffectPayload;
import dev.shieldslide.network.S2C_SurfStatePayload;
import dev.shieldslide.recipe.WaxShieldRecipe;
import dev.shieldslide.sound.ShieldSlideSounds;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerPlayer;

public final class ShieldSlideFabric implements ModInitializer {
    @Override
    public void onInitialize() {
        ShieldSlideSounds.registerAll((id, event) -> Registry.register(BuiltInRegistries.SOUND_EVENT, id, event));
        ShieldSlideComponents.registerAll((id, type) -> Registry.register(BuiltInRegistries.DATA_COMPONENT_TYPE, id, type));
        WaxShieldRecipe.registerSerializer((id, ser) -> Registry.register(BuiltInRegistries.RECIPE_SERIALIZER, id, ser));

        //? if >=26.1 {
        PayloadTypeRegistry.serverboundPlay().register(C2S_SurfActionPayload.TYPE, C2S_SurfActionPayload.STREAM_CODEC);
        PayloadTypeRegistry.clientboundPlay().register(S2C_SurfStatePayload.TYPE, S2C_SurfStatePayload.STREAM_CODEC);
        PayloadTypeRegistry.clientboundPlay().register(S2C_SurfEffectPayload.TYPE, S2C_SurfEffectPayload.STREAM_CODEC);
        //?} else {
        /*PayloadTypeRegistry.playC2S().register(C2S_SurfActionPayload.TYPE, C2S_SurfActionPayload.STREAM_CODEC);
        PayloadTypeRegistry.playS2C().register(S2C_SurfStatePayload.TYPE, S2C_SurfStatePayload.STREAM_CODEC);
        PayloadTypeRegistry.playS2C().register(S2C_SurfEffectPayload.TYPE, S2C_SurfEffectPayload.STREAM_CODEC);
        *///?}

        ShieldSlide.init(FabricLoader.getInstance().getConfigDir(), new ShieldSlide.PacketBroadcaster() {
            @Override
            public void broadcast(ServerPlayer player, S2C_SurfStatePayload payload) {
                ServerPlayNetworking.send(player, payload);
                for (ServerPlayer watcher : PlayerLookup.tracking(player)) {
                    if (watcher != player) {
                        ServerPlayNetworking.send(watcher, payload);
                    }
                }
            }

            @Override
            public void broadcastEffect(ServerPlayer player, S2C_SurfEffectPayload payload) {
                ServerPlayNetworking.send(player, payload);
                for (ServerPlayer watcher : PlayerLookup.tracking(player)) {
                    if (watcher != player) {
                        ServerPlayNetworking.send(watcher, payload);
                    }
                }
            }
        });

        ServerPlayNetworking.registerGlobalReceiver(C2S_SurfActionPayload.TYPE, (payload, context) -> {
            ServerPlayer player = context.player();
            ShieldSlide.surfManager().handleAction(player, payload);
        });

        ServerTickEvents.END_SERVER_TICK.register(server -> ShieldSlide.surfManager().onServerTick(server));

        ServerLivingEntityEvents.ALLOW_DAMAGE.register((entity, source, amount) ->
                ShieldSlide.surfManager().allowFabricDamage(entity, source, amount));

        ServerPlayConnectionEvents.DISCONNECT.register((handler, server) ->
                ShieldSlide.surfManager().onPlayerDisconnect(handler.getPlayer()));

        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
                TestTrackBuilder.register(dispatcher));
    }
}
//?}
