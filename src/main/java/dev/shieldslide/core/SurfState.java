package dev.shieldslide.core;

public enum SurfState {
    IDLE,
    MOUNTING,
    SURFING,
    AIRBORNE_SURF,
    DISMOUNTING;

    public boolean isActive() {
        return this == MOUNTING || this == SURFING || this == AIRBORNE_SURF;
    }

    public static SurfState fromOrdinal(int ordinal) {
        SurfState[] values = values();
        if (ordinal < 0 || ordinal >= values.length) {
            return IDLE;
        }
        return values[ordinal];
    }
}
