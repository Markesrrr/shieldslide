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
        public float strafeInput = 0.0f;
        public float prevSmoothStrafe = 0.0f;
        public float smoothStrafe = 0.0f;
        public float forwardInput = 0.0f;
        public float prevSmoothForward = 0.0f;
        public float smoothForward = 0.0f;
        public int prevMountAnimTicks = 0;
        public int mountAnimTicks = 0;
        public float prevLandSquash = 0.0f;
        public float landSquash = 0.0f;
        public int prevSpinTicks = 0;
        public int airTicks = 0;
        public boolean wasAirborne = false;
        public double simVx = 0.0;
        public double simVz = 0.0;
        public boolean simInitialized = false;
        public int jumpGraceTicks = 0;
        public int spinImpulseCooldown = 0;
        public int staleTicks = 0;

        public boolean isActive() {
            return state.isActive();
        }

        private static float lerp(float pt, float prev, float cur) {
            float t = Math.max(0.0f, Math.min(1.0f, pt));
            return prev + (cur - prev) * t;
        }

        public float interpolatedSlopePitch() {
            return smoothSlopePitch;
        }

        public float interpolatedCarveRoll() {
            return smoothCarveRoll;
        }

        public float lerpSpeed(float pt) {
            return lerp(pt, prevSpeed, smoothSpeed);
        }

        public float lerpSlopePitch(float pt) {
            return lerp(pt, prevSlopePitch, smoothSlopePitch);
        }

        public float lerpCarveRoll(float pt) {
            return lerp(pt, prevCarveRoll, smoothCarveRoll);
        }

        public float lerpForward(float pt) {
            return lerp(pt, prevSmoothForward, smoothForward);
        }

        public float lerpSignedCarve(float pt) {
            float st = lerp(pt, prevSmoothStrafe, smoothStrafe);
            float rl = lerp(pt, prevCarveRoll, smoothCarveRoll);
            float raw = st * 0.75f + (rl / 8.0f) * 0.65f;
            return Math.max(-1.25f, Math.min(1.25f, raw));
        }

        public float lerpLandSquash(float pt) {
            return lerp(pt, prevLandSquash, landSquash);
        }

        public float lerpMountHop(float pt) {
            float m = lerp(pt, prevMountAnimTicks, mountAnimTicks);
            if (m <= 0.0f) {
                return 0.0f;
            }
            return (float) Math.sin((m / 8.0f) * Math.PI) * 0.14f;
        }

        public float lerpMountFlip(float pt) {
            float m = lerp(pt, prevMountAnimTicks, mountAnimTicks);
            if (m <= 4.0f) {
                return 90.0f;
            }
            return Math.max(0.0f, Math.min(90.0f, (1.0f - (m - 4.0f) / 4.0f) * 90.0f));
        }

        public float carveIntensity() {
            return Math.min(1.25f, Math.max(Math.abs(smoothStrafe), Math.abs(smoothCarveRoll) / 8.0f));
        }

        public float signedCarve() {
            float raw = smoothStrafe * 0.75f + (smoothCarveRoll / 8.0f) * 0.65f;
            return Math.max(-1.25f, Math.min(1.25f, raw));
        }

        public float lerpSpinAngle(float pt) {
            float st = lerp(pt, prevSpinTicks, spinTicks);
            if (st <= 0.0f) {
                return 0.0f;
            }
            float p = Math.max(0.0f, Math.min(1.0f, 1.0f - (st / 12.0f)));
            float eased = 1.0f - (1.0f - p) * (1.0f - p);
            return eased * 360.0f;
        }

        public float interpolatedSpinAngle() {
            return lerpSpinAngle(1.0f);
        }
    }

    private static final Map<Integer, SurfSnapshot> SNAPSHOTS = new HashMap<>();

    private ClientSurfTracker() {
    }

    public static void startLocalOptimistic(int entityId, boolean offhand, boolean waxed, int waxTicks) {
        SurfSnapshot snap = SNAPSHOTS.computeIfAbsent(entityId, id -> new SurfSnapshot());
        snap.state = SurfState.MOUNTING;
        snap.surface = SurfaceCategory.AIR;
        snap.offhand = offhand;
        snap.waxed = waxed;
        snap.waxTicks = waxTicks;
        snap.speed = Math.max(snap.speed, 0.36f);
        snap.smoothSpeed = Math.max(snap.smoothSpeed, 0.36f);
        snap.prevMountAnimTicks = 8;
        snap.mountAnimTicks = 8;
        snap.prevLandSquash = 0.35f;
        snap.landSquash = 0.35f;
        snap.simInitialized = false;
        snap.jumpGraceTicks = 0;
        snap.staleTicks = 0;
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
            snap.prevSmoothStrafe = snap.smoothStrafe;
            snap.prevSmoothForward = snap.smoothForward;
            snap.prevMountAnimTicks = snap.mountAnimTicks;
            snap.prevLandSquash = snap.landSquash;
            snap.prevSpinTicks = snap.spinTicks;
            snap.smoothSlopePitch += (snap.slopePitch - snap.smoothSlopePitch) * 0.25f;
            snap.smoothCarveRoll += (snap.carveRoll - snap.smoothCarveRoll) * 0.28f;
            snap.smoothSpeed += (snap.speed - snap.smoothSpeed) * 0.30f;
            snap.smoothStrafe += (snap.strafeInput - snap.smoothStrafe) * 0.26f;
            snap.smoothForward += (snap.forwardInput - snap.smoothForward) * 0.22f;
            if (snap.mountAnimTicks > 0) {
                snap.mountAnimTicks--;
            }
            if (snap.jumpGraceTicks > 0) {
                snap.jumpGraceTicks--;
            }
            if (snap.spinImpulseCooldown > 0) {
                snap.spinImpulseCooldown--;
            }
            snap.landSquash *= 0.72f;
            if (snap.landSquash < 0.01f) {
                snap.landSquash = 0.0f;
            }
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
