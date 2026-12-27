package dev.shieldslide.network;

import dev.shieldslide.ShieldSlide;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

public record C2S_SurfActionPayload(
        int actionOrdinal,
        float moveForward,
        float moveStrafe,
        float yaw
) implements CustomPacketPayload {
    public static final int ACTION_START_SURF = 0;
    public static final int ACTION_STOP_SURF = 1;
    public static final int ACTION_INPUT_TICK = 2;
    public static final int ACTION_SPIN_BOOST = 3;
    public static final int ACTION_RAMP_JUMP = 4;

    public static final CustomPacketPayload.Type<C2S_SurfActionPayload> TYPE =
            new CustomPacketPayload.Type<>(ShieldSlide.id("surf_action"));

    public static final StreamCodec<ByteBuf, C2S_SurfActionPayload> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, C2S_SurfActionPayload::actionOrdinal,
            ByteBufCodecs.FLOAT, C2S_SurfActionPayload::moveForward,
            ByteBufCodecs.FLOAT, C2S_SurfActionPayload::moveStrafe,
            ByteBufCodecs.FLOAT, C2S_SurfActionPayload::yaw,
            C2S_SurfActionPayload::new
    );

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
