//? if neoforge {
/*package dev.shieldslide.platform;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.TestTrackBuilder;
import dev.shieldslide.item.ShieldSlideComponents;
import dev.shieldslide.network.C2S_SurfActionPayload;
import dev.shieldslide.network.S2C_SurfEffectPayload;
import dev.shieldslide.network.S2C_SurfStatePayload;
import dev.shieldslide.recipe.WaxShieldRecipe;
import dev.shieldslide.sound.ShieldSlideSounds;
import java.util.function.Consumer;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.loading.FMLPaths;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.living.LivingFallEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(ShieldSlide.MOD_ID)
public final class ShieldSlideNeoForge {
    private static final DeferredRegister<SoundEvent> SOUND_EVENTS =
            DeferredRegister.create(Registries.SOUND_EVENT, ShieldSlide.MOD_ID);
    private static final DeferredRegister<DataComponentType<?>> DATA_COMPONENTS =
            DeferredRegister.create(Registries.DATA_COMPONENT_TYPE, ShieldSlide.MOD_ID);
    private static final DeferredRegister<RecipeSerializer<?>> RECIPE_SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, ShieldSlide.MOD_ID);

    static Consumer<S2C_SurfStatePayload> clientStateHandler = payload -> {};
    static Consumer<S2C_SurfEffectPayload> clientEffectHandler = payload -> {};

    public ShieldSlideNeoForge(IEventBus modBus) {
        ShieldSlideSounds.registerAll((id, event) -> SOUND_EVENTS.register(id.getPath(), () -> event));
        ShieldSlideComponents.registerAll((id, type) -> DATA_COMPONENTS.register(id.getPath(), () -> type));
        WaxShieldRecipe.registerSerializer((id, ser) -> RECIPE_SERIALIZERS.register(id.getPath(), () -> ser));

        SOUND_EVENTS.register(modBus);
        DATA_COMPONENTS.register(modBus);
        RECIPE_SERIALIZERS.register(modBus);

        modBus.addListener(this::onRegisterPayloads);
        NeoForge.EVENT_BUS.addListener(this::onServerTickPost);
        NeoForge.EVENT_BUS.addListener(this::onLivingFall);
        NeoForge.EVENT_BUS.addListener(this::onPlayerLoggedOut);
        NeoForge.EVENT_BUS.addListener(this::onRegisterCommands);

        ShieldSlide.init(FMLPaths.CONFIGDIR.get(), new ShieldSlide.PacketBroadcaster() {
            @Override
            public void broadcast(ServerPlayer player, S2C_SurfStatePayload payload) {
                PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, payload);
            }

            @Override
            public void broadcastEffect(ServerPlayer player, S2C_SurfEffectPayload payload) {
                PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, payload);
            }
        });
    }

    private void onRegisterPayloads(RegisterPayloadHandlersEvent event) {
        PayloadRegistrar registrar = event.registrar("1");
        registrar.playToServer(
                C2S_SurfActionPayload.TYPE,
                C2S_SurfActionPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer serverPlayer) {
                        ShieldSlide.surfManager().handleAction(serverPlayer, payload);
                    }
                })
        );
        registrar.playToClient(
                S2C_SurfStatePayload.TYPE,
                S2C_SurfStatePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> clientStateHandler.accept(payload))
        );
        registrar.playToClient(
                S2C_SurfEffectPayload.TYPE,
                S2C_SurfEffectPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> clientEffectHandler.accept(payload))
        );
    }

    private void onServerTickPost(ServerTickEvent.Post event) {
        ShieldSlide.surfManager().onServerTick(event.getServer());
    }

    private void onLivingFall(LivingFallEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            float newMul = ShieldSlide.surfManager().handleNeoForgeFall(
                    player, event.getDistance(), event.getDamageMultiplier());
            event.setDamageMultiplier(newMul);
        }
    }

    private void onPlayerLoggedOut(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer serverPlayer) {
            ShieldSlide.surfManager().onPlayerDisconnect(serverPlayer);
        }
    }

    private void onRegisterCommands(RegisterCommandsEvent event) {
        TestTrackBuilder.register(event.getDispatcher());
    }
}
*///?}
