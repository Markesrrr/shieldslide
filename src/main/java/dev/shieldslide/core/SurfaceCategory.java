package dev.shieldslide.core;

public enum SurfaceCategory {
    ICE(0.015, 1.85, 0, 0x8FE9FF, "surface.shieldslide.ice"),
    BRITTLE_ICE(0.015, 1.85, 0, 0x63D8FF, "surface.shieldslide.brittle_ice"),
    SNOW(0.035, 1.55, 0, 0xEEF8FF, "surface.shieldslide.snow"),
    MUD_WET(0.045, 1.45, 160, 0x7A9B68, "surface.shieldslide.wet"),
    SOFT(0.075, 1.25, 80, 0xA6C96A, "surface.shieldslide.soft"),
    HARD(0.130, 1.05, 30, 0xFFA94D, "surface.shieldslide.hard"),
    WATER(0.050, 1.35, 0, 0x4DA6FF, "surface.shieldslide.water"),
    BRAKE(0.800, 0.20, 0, 0xE07A5F, "surface.shieldslide.brake"),
    AIR(0.008, 1.85, 0, 0xC8D8F0, "surface.shieldslide.air");

    private final double friction;
    private final double maxSpeedMul;
    private final int wearIntervalTicks;
    private final int rgbColor;
    private final String translationKey;

    SurfaceCategory(double friction, double maxSpeedMul, int wearIntervalTicks, int rgbColor, String translationKey) {
        this.friction = friction;
        this.maxSpeedMul = maxSpeedMul;
        this.wearIntervalTicks = wearIntervalTicks;
        this.rgbColor = rgbColor;
        this.translationKey = translationKey;
    }

    public double friction() {
        return friction;
    }

    public double maxSpeedMul() {
        return maxSpeedMul;
    }

    public int wearIntervalTicks() {
        return wearIntervalTicks;
    }

    public int rgbColor() {
        return rgbColor;
    }

    public String translationKey() {
        return translationKey;
    }

    public static SurfaceCategory fromOrdinal(int ordinal) {
        SurfaceCategory[] values = values();
        if (ordinal < 0 || ordinal >= values.length) {
            return SOFT;
        }
        return values[ordinal];
    }
}
