package dev.shieldslide.network;

import dev.shieldslide.ShieldSlide;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

public record S2C_SurfStatePayload(
        int entityId,
        int stateOrdinal,
        int surfaceOrdinal,
        boolean offhand,
        boolean waxed,
        int waxTicks,
        float speed,
        float slopePitch,
        float carveRoll,
        int spinTicks,
        int spinCooldownTicks,
        boolean carving
) implements CustomPacketPayload {
    public static final CustomPacketPayload.Type<S2C_SurfStatePayload> TYPE =
            new CustomPacketPayload.Type<>(ShieldSlide.id("surf_state"));

    public static final StreamCodec<ByteBuf, S2C_SurfStatePayload> STREAM_CODEC = new StreamCodec<>() {
        @Override
        public S2C_SurfStatePayload decode(ByteBuf buf) {
            return new S2C_SurfStatePayload(
                    ByteBufCodecs.VAR_INT.decode(buf),
                    ByteBufCodecs.VAR_INT.decode(buf),
                    ByteBufCodecs.VAR_INT.decode(buf),
                    ByteBufCodecs.BOOL.decode(buf),
                    ByteBufCodecs.BOOL.decode(buf),
                    ByteBufCodecs.VAR_INT.decode(buf),
                    ByteBufCodecs.FLOAT.decode(buf),
                    ByteBufCodecs.FLOAT.decode(buf),
                    ByteBufCodecs.FLOAT.decode(buf),
                    ByteBufCodecs.VAR_INT.decode(buf),
                    ByteBufCodecs.VAR_INT.decode(buf),
                    ByteBufCodecs.BOOL.decode(buf)
            );
        }

        @Override
        public void encode(ByteBuf buf, S2C_SurfStatePayload value) {
            ByteBufCodecs.VAR_INT.encode(buf, value.entityId);
            ByteBufCodecs.VAR_INT.encode(buf, value.stateOrdinal);
            ByteBufCodecs.VAR_INT.encode(buf, value.surfaceOrdinal);
            ByteBufCodecs.BOOL.encode(buf, value.offhand);
            ByteBufCodecs.BOOL.encode(buf, value.waxed);
            ByteBufCodecs.VAR_INT.encode(buf, value.waxTicks);
            ByteBufCodecs.FLOAT.encode(buf, value.speed);
            ByteBufCodecs.FLOAT.encode(buf, value.slopePitch);
            ByteBufCodecs.FLOAT.encode(buf, value.carveRoll);
            ByteBufCodecs.VAR_INT.encode(buf, value.spinTicks);
            ByteBufCodecs.VAR_INT.encode(buf, value.spinCooldownTicks);
            ByteBufCodecs.BOOL.encode(buf, value.carving);
        }
    };

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
