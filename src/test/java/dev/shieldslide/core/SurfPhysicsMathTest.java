package dev.shieldslide.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class SurfPhysicsMathTest {
    @Test
    void iceSlidesMuchFasterThanHardStone() {
        SurfPhysicsMath.PhysicsStepResult ice = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 0.0f, SurfaceCategory.ICE, false, false, false, false, 1.45, 0.80));
        SurfPhysicsMath.PhysicsStepResult stone = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 0.0f, SurfaceCategory.HARD, false, false, false, false, 1.45, 0.80));

        assertTrue(ice.speed() > stone.speed(), "Ice must retain more speed than stone");
        assertEquals(0.80 * (1.0 - 0.015), ice.speed(), 1e-4);
        assertEquals(0.80 * (1.0 - 0.130), stone.speed(), 1e-4);
    }

    @Test
    void waxReducesFrictionAndWear() {
        SurfPhysicsMath.PhysicsStepResult dry = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 0.0f, SurfaceCategory.HARD, false, false, false, false, 1.45, 0.80));
        SurfPhysicsMath.PhysicsStepResult waxed = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 0.0f, SurfaceCategory.HARD, false, false, true, false, 1.45, 0.80));

        assertTrue(waxed.speed() > dry.speed(), "Waxed shield must lose less speed");
        assertEquals(30, SurfPhysicsMath.computeWearInterval(SurfaceCategory.HARD, false, 1.0, 0.50));
        assertEquals(60, SurfPhysicsMath.computeWearInterval(SurfaceCategory.HARD, true, 1.0, 0.50));
        assertEquals(0, SurfPhysicsMath.computeWearInterval(SurfaceCategory.ICE, false, 1.0, 0.50));
        assertEquals(0, SurfPhysicsMath.computeWearInterval(SurfaceCategory.BRITTLE_ICE, true, 1.0, 0.50));
    }

    @Test
    void rainReducesFrictionOnSoftAndHardSurfaces() {
        SurfPhysicsMath.PhysicsStepResult dry = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.70, 0.0f, 0.0f, SurfaceCategory.SOFT, false, false, false, false, 1.45, 0.80));
        SurfPhysicsMath.PhysicsStepResult rain = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.70, 0.0f, 0.0f, SurfaceCategory.SOFT, false, false, false, true, 1.45, 0.80));
        assertTrue(rain.speed() > dry.speed());
    }

    @Test
    void slopeAcceleratesAndSnapsDownwardWithHardSpeedCap() {
        SurfPhysicsMath.PhysicsStepResult slope = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.60, 0.0f, 0.0f, SurfaceCategory.SNOW, true, false, false, false, 1.45, 0.80));
        assertTrue(slope.speed() > 0.60);
        assertEquals(SurfPhysicsMath.DOWNWARD_SNAP, slope.downwardSnap(), 1e-6);

        SurfPhysicsMath.PhysicsStepResult capped = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 2.50, 0.0f, 0.0f, SurfaceCategory.ICE, true, false, true, false, 1.45, 0.80));
        assertTrue(capped.speed() <= 1.45 + 1e-6);
    }

    @Test
    void carvingClampsRollAndTrimsSpeed() {
        SurfPhysicsMath.PhysicsStepResult straight = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 0.0f, SurfaceCategory.ICE, false, false, false, false, 1.45, 0.80));
        SurfPhysicsMath.PhysicsStepResult carve = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 65.0f, 1.0f, SurfaceCategory.ICE, false, false, false, false, 1.45, 0.80));

        assertTrue(carve.carving());
        assertTrue(carve.carveRollDeg() > 0.0f, "Right carve must produce positive carve roll matching strafeInput");
        assertTrue(carve.speed() < straight.speed());
        assertTrue(Math.abs(carve.carveRollDeg()) <= SurfPhysicsMath.MAX_CARVE_ROLL_DEG + 1e-4);
    }

    @Test
    void airborneTurningIsGentlerThanGroundCarving() {
        SurfPhysicsMath.PhysicsStepResult ground = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 1.0f, SurfaceCategory.SNOW, false, false, false, false, 1.45, 0.80));
        SurfPhysicsMath.PhysicsStepResult air = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 1.0f, SurfaceCategory.AIR, false, false, false, false, 1.45, 0.80));
        assertTrue(Math.abs(air.newVx()) < Math.abs(ground.newVx()), "Airborne turn rate must be gentler than ground carving");
    }

    @Test
    void brakeSurfaceLocksSpeedDown() {
        SurfPhysicsMath.PhysicsStepResult brake = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 1.20, 0.0f, 0.0f, SurfaceCategory.BRAKE, true, false, true, false, 1.45, 0.80));
        assertTrue(brake.speed() <= SurfPhysicsMath.BASE_SURF_SPEED * SurfaceCategory.BRAKE.maxSpeedMul() + 1e-6);
        assertEquals(0.0, brake.downwardSnap(), 1e-6);
    }

    @Test
    void slopeFallCushionVsFlat() {
        SurfPhysicsMath.FallCushionResult slope = SurfPhysicsMath.computeSlopeFall(10.0, 7.0f, true, true, 0.50, 0.15);
        assertEquals(0.0f, slope.damageMultiplier(), 1e-5);
        assertTrue(slope.kineticHorizontalBoost() > 0.0);

        SurfPhysicsMath.FallCushionResult hugeSlope = SurfPhysicsMath.computeSlopeFall(30.0, 27.0f, true, true, 0.50, 0.15);
        assertEquals(0.15f, hugeSlope.damageMultiplier(), 1e-5);
        assertTrue(hugeSlope.kineticHorizontalBoost() > 0.0);

        SurfPhysicsMath.FallCushionResult flat = SurfPhysicsMath.computeSlopeFall(10.0, 7.0f, false, true, 0.50, 0.15);
        assertEquals(0.85f, flat.damageMultiplier(), 1e-5);
        assertEquals(0.0, flat.kineticHorizontalBoost(), 1e-6);

        SurfPhysicsMath.FallCushionResult idle = SurfPhysicsMath.computeSlopeFall(10.0, 7.0f, true, false, 0.50, 0.15);
        assertEquals(1.0f, idle.damageMultiplier(), 1e-5);
    }

    @Test
    void rampJumpPreservesHorizontalAndBoostsVertical() {
        SurfPhysicsMath.RampJumpResult jr = SurfPhysicsMath.computeRampJump(0.75, -0.45);
        assertEquals(0.75, jr.vx(), 1e-6);
        assertEquals(-0.45, jr.vz(), 1e-6);
        assertEquals(SurfPhysicsMath.VANILLA_JUMP_VY * 1.25, jr.vy(), 1e-5);
    }

    @Test
    void hydroplaneThresholds() {
        assertFalse(SurfPhysicsMath.canHydroplane(0.55, 0));
        assertTrue(SurfPhysicsMath.canHydroplane(0.65, 0));
        assertTrue(SurfPhysicsMath.canHydroplane(0.45, 8));
        assertFalse(SurfPhysicsMath.canHydroplane(0.30, 8));
        assertFalse(SurfPhysicsMath.canHydroplane(0.90, 15));
    }

    @Test
    void strafeSteersInCorrectDirectionWhenFacingSouth() {
        SurfPhysicsMath.PhysicsStepResult right = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, 1.0f, SurfaceCategory.ICE, false, false, false, false, 1.45, 0.80));
        SurfPhysicsMath.PhysicsStepResult left = SurfPhysicsMath.step(new SurfPhysicsMath.PhysicsStepInput(
                0.0, 0.80, 0.0f, -1.0f, SurfaceCategory.ICE, false, false, false, false, 1.45, 0.80));

        assertTrue(right.newVx() < 0.0, "Pressing D (+1) facing South (+Z) must steer right (-X)");
        assertTrue(left.newVx() > 0.0, "Pressing A (-1) facing South (+Z) must steer left (+X)");
    }

    @Test
    void mobBowlingScaling() {
        assertFalse(SurfPhysicsMath.computeMobBowling(0.40, false, 3).active());
        SurfPhysicsMath.BowlingResult hit = SurfPhysicsMath.computeMobBowling(0.95, false, 3);
        assertTrue(hit.active());
        assertTrue(hit.damage() >= 4.0f && hit.damage() <= 8.0f);
        assertEquals(3, hit.durabilityCost());

        SurfPhysicsMath.BowlingResult waxHit = SurfPhysicsMath.computeMobBowling(1.40, true, 3);
        assertEquals(8.0f, waxHit.damage(), 1e-4);
        assertEquals(2, waxHit.durabilityCost());
    }
}
