package dev.shieldslide;

import dev.shieldslide.config.ShieldSlideConfig;
import dev.shieldslide.core.ServerSurfManager;
import dev.shieldslide.network.S2C_SurfEffectPayload;
import dev.shieldslide.network.S2C_SurfStatePayload;
import java.nio.file.Path;
import net.minecraft.server.level.ServerPlayer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
//? if >=26.1 {
import net.minecraft.resources.Identifier;
//?} else {
/*import net.minecraft.resources.ResourceLocation;
*///?}

public final class ShieldSlide {
    public static final String MOD_ID = "shieldslide";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    public interface PacketBroadcaster {
        void broadcast(ServerPlayer player, S2C_SurfStatePayload payload);

        void broadcastEffect(ServerPlayer player, S2C_SurfEffectPayload payload);
    }

    private static ShieldSlideConfig config = new ShieldSlideConfig();
    private static final ServerSurfManager SURF_MANAGER = new ServerSurfManager();
    private static PacketBroadcaster broadcaster = new PacketBroadcaster() {
        @Override
        public void broadcast(ServerPlayer player, S2C_SurfStatePayload payload) {
        }

        @Override
        public void broadcastEffect(ServerPlayer player, S2C_SurfEffectPayload payload) {
        }
    };

    private ShieldSlide() {
    }

    public static void init(Path configDir, PacketBroadcaster packetBroadcaster) {
        config = ShieldSlideConfig.load(configDir.resolve(MOD_ID + ".json"));
        broadcaster = packetBroadcaster;
        LOGGER.info("ShieldSlide initialized (maxSpeed={}, brittleIceCrack={}, hydroplane={})",
                config.maxSpeedBlocksPerTick, config.enableBrittleIceCrack, config.enableHydroplaning);
    }

    public static ShieldSlideConfig config() {
        return config;
    }

    public static ServerSurfManager surfManager() {
        return SURF_MANAGER;
    }

    public static PacketBroadcaster broadcaster() {
        return broadcaster;
    }

    //? if >=26.1 {
    public static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MOD_ID, path);
    }
    //?} else {
    /*public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(MOD_ID, path);
    }
    *///?}
}
