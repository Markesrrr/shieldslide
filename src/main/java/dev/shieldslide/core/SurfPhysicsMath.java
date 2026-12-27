package dev.shieldslide.core;

public final class SurfPhysicsMath {
    public static final double BASE_SURF_SPEED = 0.92;
    public static final double SLOPE_ACCEL = 0.044;
    public static final double SLOPE_DROP_ACCEL = 0.030;
    public static final double DOWNWARD_SNAP = -0.26;
    public static final double TURN_RATE_RAD = 0.12;
    public static final double AIR_TURN_RATE_RAD = 0.042;
    public static final double CARVE_ANGLE_THRESHOLD = 0.04;
    public static final double CARVE_SPEED_TRIM = 0.975;
    public static final double FORWARD_TUCK_PUSH = 0.018;
    public static final double BRAKE_INPUT_DRAG = 0.87;
    public static final double RAIN_FRICTION_FACTOR = 0.75;
    public static final double UPHILL_DRAG_FACTOR = 0.90;
    public static final double MAX_CARVE_ROLL_DEG = 8.0;
    public static final double HYDROPLANE_ENTER_SPEED = 0.65;
    public static final double HYDROPLANE_CONTINUE_SPEED = 0.38;
    public static final int HYDROPLANE_MAX_TICKS = 14;
    public static final double BOWLING_MIN_SPEED = 0.55;
    public static final double VANILLA_JUMP_VY = 0.42;
    public static final double RAMP_JUMP_VY = VANILLA_JUMP_VY * 1.25;
    public static final double SPIN_BOOST_IMPULSE = 0.16;
    public static final double DISMOUNT_SPEED_THRESHOLD = 0.06;
    public static final double SAFE_SLOPE_FALL_DISTANCE = 24.0;

    private SurfPhysicsMath() {
    }

    public record PhysicsStepInput(
            double vx,
            double vz,
            float yawDeg,
            float strafeInput,
            SurfaceCategory surface,
            boolean onSlope,
            boolean uphillStep,
            boolean waxed,
            boolean wetRain,
            double maxSpeedCap,
            double waxFrictionMul,
            float forwardInput,
            double slopeDrop
    ) {
        public PhysicsStepInput(
                double vx,
                double vz,
                float yawDeg,
                float strafeInput,
                SurfaceCategory surface,
                boolean onSlope,
                boolean uphillStep,
                boolean waxed,
                boolean wetRain,
                double maxSpeedCap,
                double waxFrictionMul
        ) {
            this(vx, vz, yawDeg, strafeInput, surface, onSlope, uphillStep, waxed, wetRain,
                    maxSpeedCap, waxFrictionMul, 0.0f, onSlope ? 1.0 : 0.0);
        }
    }

    public record PhysicsStepResult(
            double newVx,
            double newVz,
            double speed,
            float carveRollDeg,
            boolean carving,
            double downwardSnap
    ) {
    }

    public record FallCushionResult(
            float damageMultiplier,
            double kineticHorizontalBoost
    ) {
    }

    public record BowlingResult(
            boolean active,
            float damage,
            double knockback,
            int durabilityCost
    ) {
    }

    public record RampJumpResult(
            double vx,
            double vy,
            double vz
    ) {
    }

    public static PhysicsStepResult step(PhysicsStepInput in) {
        double speed = Math.hypot(in.vx, in.vz);
        double lookRad = Math.toRadians(in.yawDeg);
        // Minecraft yaw: forward = (-sin(yaw), cos(yaw))
        double forwardX = -Math.sin(lookRad);
        double forwardZ = Math.cos(lookRad);
        double targetAngle = Math.atan2(forwardZ, forwardX) + Math.toRadians(in.strafeInput * 44.0);

        double curAngle = speed > 1e-4 ? Math.atan2(in.vz, in.vx) : targetAngle;
        double deltaAngle = wrapRadians(targetAngle - curAngle);
        double turnLimit = in.surface == SurfaceCategory.AIR ? AIR_TURN_RATE_RAD : TURN_RATE_RAD;
        double maxTurn = Math.max(-turnLimit, Math.min(turnLimit, deltaAngle));
        double newAngle = curAngle + maxTurn;

        boolean braking = in.forwardInput < -0.1f;
        boolean tucking = in.forwardInput > 0.1f;
        boolean carving = (speed > 0.22 && Math.abs(deltaAngle) > CARVE_ANGLE_THRESHOLD) || (braking && speed > 0.18);
        double rollTarget = clamp(deltaAngle * 26.0, -MAX_CARVE_ROLL_DEG, MAX_CARVE_ROLL_DEG);
        if (speed < 0.15) {
            rollTarget = 0.0;
        }

        double effFriction = in.surface.friction();
        if (in.waxed) {
            effFriction *= in.waxFrictionMul;
        }
        if (tucking) {
            effFriction *= 0.90;
        }
        if (in.wetRain && (in.surface == SurfaceCategory.SOFT || in.surface == SurfaceCategory.HARD)) {
            effFriction *= RAIN_FRICTION_FACTOR;
        }
        effFriction = clamp(effFriction, 0.0, 0.95);

        double newSpeed = speed * (1.0 - effFriction);
        if (tucking && in.surface != SurfaceCategory.AIR && in.surface != SurfaceCategory.BRAKE) {
            newSpeed += FORWARD_TUCK_PUSH;
        }
        if (braking) {
            newSpeed *= BRAKE_INPUT_DRAG;
        } else if (carving) {
            newSpeed *= CARVE_SPEED_TRIM;
        }
        if (in.uphillStep) {
            newSpeed *= UPHILL_DRAG_FACTOR;
        }

        double vx = Math.cos(newAngle) * newSpeed;
        double vz = Math.sin(newAngle) * newSpeed;

        double downwardSnap = 0.0;
        if (in.onSlope && in.surface != SurfaceCategory.BRAKE) {
            double slopeDirX = Math.cos(newAngle);
            double slopeDirZ = Math.sin(newAngle);
            double dropFactor = clamp(in.slopeDrop, 0.0, 2.5);
            double accel = SLOPE_ACCEL + SLOPE_DROP_ACCEL * dropFactor;
            vx += slopeDirX * accel;
            vz += slopeDirZ * accel;
            downwardSnap = DOWNWARD_SNAP;
        }

        double surfaceCap = BASE_SURF_SPEED * in.surface.maxSpeedMul();
        double cap = Math.min(in.maxSpeedCap, surfaceCap);
        double finalSpeed = Math.hypot(vx, vz);
        if (finalSpeed > cap && finalSpeed > 1e-6) {
            double scale = cap / finalSpeed;
            vx *= scale;
            vz *= scale;
            finalSpeed = cap;
        }

        if (in.surface == SurfaceCategory.BRAKE) {
            finalSpeed = Math.min(finalSpeed, BASE_SURF_SPEED * SurfaceCategory.BRAKE.maxSpeedMul());
            double current = Math.hypot(vx, vz);
            if (current > finalSpeed && current > 1e-6) {
                double scale = finalSpeed / current;
                vx *= scale;
                vz *= scale;
            }
        }

        return new PhysicsStepResult(vx, vz, finalSpeed, (float) rollTarget, carving, downwardSnap);
    }

    public static FallCushionResult computeSlopeFall(
            double fallDistance,
            float rawDamage,
            boolean onSlope,
            boolean surfing,
            double slopeReduction,
            double flatReduction
    ) {
        if (!surfing || rawDamage <= 0.0f || fallDistance <= 3.0) {
            return new FallCushionResult(1.0f, 0.0);
        }
        if (onSlope) {
            double boost = Math.min(0.55, Math.max(0.0, (fallDistance - 2.0) * 0.04));
            if (fallDistance <= SAFE_SLOPE_FALL_DISTANCE) {
                return new FallCushionResult(0.0f, boost);
            }
            return new FallCushionResult(0.15f, boost);
        }
        float mul = (float) clamp(1.0 - flatReduction, 0.0, 1.0);
        return new FallCushionResult(mul, 0.0);
    }

    public static int computeWearInterval(
            SurfaceCategory surface,
            boolean waxed,
            double wearMultiplier,
            double waxWearMul
    ) {
        if (surface.wearIntervalTicks() <= 0 || wearMultiplier <= 0.0) {
            return 0;
        }
        double effectiveWax = waxed ? clamp(waxWearMul, 0.0, 1.0) : 1.0;
        if (effectiveWax <= 0.0) {
            return 0;
        }
        return Math.max(1, (int) Math.round(surface.wearIntervalTicks() / wearMultiplier / effectiveWax));
    }

    public static BowlingResult computeMobBowling(double speed, boolean waxed, int baseDurabilityCost) {
        if (speed < BOWLING_MIN_SPEED) {
            return new BowlingResult(false, 0.0f, 0.0, 0);
        }
        double t = clamp((speed - BOWLING_MIN_SPEED) / 0.80, 0.0, 1.0);
        float damage = (float) (4.0 + 4.0 * t); // 2 to 4 hearts
        double knockback = 0.85 + 0.50 * t;
        int cost = baseDurabilityCost <= 0 ? 0 : (waxed ? Math.max(1, baseDurabilityCost - 1) : baseDurabilityCost);
        return new BowlingResult(true, damage, knockback, cost);
    }

    public static RampJumpResult computeRampJump(double vx, double vz) {
        return new RampJumpResult(vx, RAMP_JUMP_VY, vz);
    }

    public static boolean canHydroplane(double speed, int hydroplaneTicks) {
        if (hydroplaneTicks <= 0) {
            return speed >= HYDROPLANE_ENTER_SPEED;
        }
        return hydroplaneTicks <= HYDROPLANE_MAX_TICKS && speed >= HYDROPLANE_CONTINUE_SPEED;
    }

    public static double wrapRadians(double angle) {
        while (angle <= -Math.PI) {
            angle += Math.PI * 2.0;
        }
        while (angle > Math.PI) {
            angle -= Math.PI * 2.0;
        }
        return angle;
    }

    public static double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }
}
