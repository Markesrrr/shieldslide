package dev.shieldslide.network;

import dev.shieldslide.ShieldSlide;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

public record S2C_SurfEffectPayload(
        int effectOrdinal,
        double x,
        double y,
        double z,
        float intensity
) implements CustomPacketPayload {
    public static final int EFFECT_MOUNT = 0;
    public static final int EFFECT_DISMOUNT = 1;
    public static final int EFFECT_SPIN_BOOST = 2;
    public static final int EFFECT_MOB_BOWL = 3;
    public static final int EFFECT_BRAKE_TOSS = 4;
    public static final int EFFECT_SLOPE_CUSHION = 5;
    public static final int EFFECT_WAX_EXPIRED = 6;
    public static final int EFFECT_BRITTLE_CRACK = 7;

    public static final CustomPacketPayload.Type<S2C_SurfEffectPayload> TYPE =
            new CustomPacketPayload.Type<>(ShieldSlide.id("surf_effect"));

    public static final StreamCodec<ByteBuf, S2C_SurfEffectPayload> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, S2C_SurfEffectPayload::effectOrdinal,
            ByteBufCodecs.DOUBLE, S2C_SurfEffectPayload::x,
            ByteBufCodecs.DOUBLE, S2C_SurfEffectPayload::y,
            ByteBufCodecs.DOUBLE, S2C_SurfEffectPayload::z,
            ByteBufCodecs.FLOAT, S2C_SurfEffectPayload::intensity,
            S2C_SurfEffectPayload::new
    );

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
