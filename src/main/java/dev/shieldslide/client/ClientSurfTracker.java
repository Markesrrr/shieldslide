package dev.shieldslide.client;

import dev.shieldslide.core.SurfState;
import dev.shieldslide.core.SurfaceCategory;
import dev.shieldslide.network.S2C_SurfStatePayload;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

public final class ClientSurfTracker {
    public static final class SurfSnapshot {
        public SurfState state = SurfState.IDLE;
        public SurfaceCategory surface = SurfaceCategory.AIR;
        public boolean offhand = false;
        public boolean waxed = false;
        public int waxTicks = 0;
        public float speed = 0.0f;
        public float slopePitch = 0.0f;
        public float carveRoll = 0.0f;
        public int spinTicks = 0;
        public int spinCooldownTicks = 0;
        public boolean carving = false;

        public float prevSlopePitch = 0.0f;
        public float smoothSlopePitch = 0.0f;
        public float prevCarveRoll = 0.0f;
        public float smoothCarveRoll = 0.0f;
        public float prevSpeed = 0.0f;
        public float smoothSpeed = 0.0f;
        public int staleTicks = 0;

        public boolean isActive() {
            return state.isActive();
        }

        public float interpolatedSlopePitch() {
            return smoothSlopePitch;
        }

        public float interpolatedCarveRoll() {
            return smoothCarveRoll;
        }

        public float interpolatedSpinAngle() {
            if (spinTicks <= 0) {
                return 0.0f;
            }
            float progress = 1.0f - (spinTicks / 12.0f);
            return Math.max(0.0f, Math.min(360.0f, progress * 360.0f));
        }
    }

    private static final Map<Integer, SurfSnapshot> SNAPSHOTS = new HashMap<>();

    private ClientSurfTracker() {
    }

    public static void update(S2C_SurfStatePayload payload) {
        SurfState state = SurfState.fromOrdinal(payload.stateOrdinal());
        if (!state.isActive()) {
            SNAPSHOTS.remove(payload.entityId());
            return;
        }
        SurfSnapshot snap = SNAPSHOTS.computeIfAbsent(payload.entityId(), id -> new SurfSnapshot());
        snap.state = state;
        snap.surface = SurfaceCategory.fromOrdinal(payload.surfaceOrdinal());
        snap.offhand = payload.offhand();
        snap.waxed = payload.waxed();
        snap.waxTicks = payload.waxTicks();
        snap.speed = payload.speed();
        snap.slopePitch = payload.slopePitch();
        snap.carveRoll = payload.carveRoll();
        snap.spinTicks = payload.spinTicks();
        snap.spinCooldownTicks = payload.spinCooldownTicks();
        snap.carving = payload.carving();
        snap.staleTicks = 0;
    }

    public static void tick() {
        Iterator<Map.Entry<Integer, SurfSnapshot>> it = SNAPSHOTS.entrySet().iterator();
        while (it.hasNext()) {
            SurfSnapshot snap = it.next().getValue();
            snap.prevSlopePitch = snap.smoothSlopePitch;
            snap.prevCarveRoll = snap.smoothCarveRoll;
            snap.prevSpeed = snap.smoothSpeed;
            snap.smoothSlopePitch += (snap.slopePitch - snap.smoothSlopePitch) * 0.25f;
            snap.smoothCarveRoll += (snap.carveRoll - snap.smoothCarveRoll) * 0.28f;
            snap.smoothSpeed += (snap.speed - snap.smoothSpeed) * 0.30f;
            if (snap.spinTicks > 0) {
                snap.spinTicks--;
            }
            if (snap.spinCooldownTicks > 0) {
                snap.spinCooldownTicks--;
            }
            snap.staleTicks++;
            if (snap.staleTicks > 80) {
                it.remove();
            }
        }
    }

    public static SurfSnapshot get(int entityId) {
        return SNAPSHOTS.get(entityId);
    }

    public static boolean isSurfing(int entityId) {
        SurfSnapshot snap = SNAPSHOTS.get(entityId);
        return snap != null && snap.isActive();
    }

    public static void clear() {
        SNAPSHOTS.clear();
    }
}
