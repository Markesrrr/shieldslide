package dev.shieldslide.client;

import dev.shieldslide.ShieldSlide;
import dev.shieldslide.core.SurfaceCategory;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

public final class SurfParticleSpawner {
    private SurfParticleSpawner() {
    }

    public static void spawnForPlayer(Minecraft mc, Player player, ClientSurfTracker.SurfSnapshot snap) {
        if (!ShieldSlide.config().spawnParticles || mc.level == null || player == null || snap == null || !snap.isActive()) {
            return;
        }
        ClientLevel level = mc.level;
        RandomSource rng = level.getRandom();
        float speed = snap.smoothSpeed;
        if (speed < 0.12f) {
            return;
        }
        Vec3 pos = player.position();
        double rad = Math.toRadians(player.getYRot());
        double backX = Math.sin(rad);
        double backZ = -Math.cos(rad);
        double sideX = -backZ;
        double sideZ = backX;

        int count = snap.carving ? 5 : (speed > 0.65f ? 3 : 2);
        ParticleOptions primary = particleForSurface(snap.surface);
        if (primary != null) {
            for (int i = 0; i < count; i++) {
                double spread = (rng.nextDouble() - 0.5) * (snap.carving ? 0.65 : 0.38);
                double px = pos.x + backX * 0.38 + sideX * spread;
                double py = pos.y + 0.08 + rng.nextDouble() * 0.12;
                double pz = pos.z + backZ * 0.38 + sideZ * spread;
                double vx = backX * (0.08 + rng.nextDouble() * 0.12) + sideX * spread * 0.15;
                double vy = 0.05 + rng.nextDouble() * (snap.surface == SurfaceCategory.SNOW ? 0.16 : 0.09);
                double vz = backZ * (0.08 + rng.nextDouble() * 0.12) + sideZ * spread * 0.15;
                level.addParticle(primary, px, py, pz, vx, vy, vz);
            }
        }

        // Extra directional lateral carve spray kicking outward off the carving edge!
        if (primary != null && Math.abs(snap.signedCarve()) > 0.25f && snap.surface != SurfaceCategory.AIR) {
            double outsideSign = snap.signedCarve() > 0.0f ? -1.0 : 1.0;
            int sprayCount = Math.abs(snap.signedCarve()) > 0.65f ? 4 : 3;
            for (int i = 0; i < sprayCount; i++) {
                double px = pos.x + sideX * outsideSign * (0.28 + rng.nextDouble() * 0.18) + backX * (0.15 + rng.nextDouble() * 0.25);
                double py = pos.y + 0.06 + rng.nextDouble() * 0.14;
                double pz = pos.z + sideZ * outsideSign * (0.28 + rng.nextDouble() * 0.18) + backZ * (0.15 + rng.nextDouble() * 0.25);
                double latSpd = 0.14 + rng.nextDouble() * 0.16;
                double vx = sideX * outsideSign * latSpd + backX * (0.06 + rng.nextDouble() * 0.08);
                double vy = 0.09 + rng.nextDouble() * (snap.surface == SurfaceCategory.SNOW ? 0.18 : 0.11);
                double vz = sideZ * outsideSign * latSpd + backZ * (0.06 + rng.nextDouble() * 0.08);
                level.addParticle(primary, px, py, pz, vx, vy, vz);
            }
        }

        // Extra spark shower on stone/metal/calcite
        if (snap.surface == SurfaceCategory.HARD && speed > 0.28f) {
            for (int i = 0; i < (snap.carving ? 3 : 2); i++) {
                double sx = pos.x + backX * 0.25 + (rng.nextDouble() - 0.5) * 0.35;
                double sy = pos.y + 0.05;
                double sz = pos.z + backZ * 0.25 + (rng.nextDouble() - 0.5) * 0.35;
                level.addParticle(ParticleTypes.FLAME, sx, sy, sz,
                        backX * 0.12 + (rng.nextDouble() - 0.5) * 0.08,
                        0.08 + rng.nextDouble() * 0.08,
                        backZ * 0.12 + (rng.nextDouble() - 0.5) * 0.08);
            }
        }

        // Golden wax shimmer flecks
        if (snap.waxed && rng.nextInt(3) == 0) {
            level.addParticle(
                    ParticleTypes.WAX_ON,
                    pos.x + (rng.nextDouble() - 0.5) * 0.5,
                    pos.y + 0.15 + rng.nextDouble() * 0.25,
                    pos.z + (rng.nextDouble() - 0.5) * 0.5,
                    0.0, 0.03, 0.0
            );
        }

        // Spin ring burst
        if (snap.spinTicks > 8) {
            double angle = rng.nextDouble() * Math.PI * 2.0;
            level.addParticle(
                    ParticleTypes.CLOUD,
                    pos.x + Math.cos(angle) * 0.75,
                    pos.y + 0.35,
                    pos.z + Math.sin(angle) * 0.75,
                    Math.cos(angle) * 0.16,
                    0.02,
                    Math.sin(angle) * 0.16
            );
        }
    }

    private static ParticleOptions particleForSurface(SurfaceCategory category) {
        return switch (category) {
            case ICE, BRITTLE_ICE -> ParticleTypes.SNOWFLAKE;
            case SNOW -> ParticleTypes.SNOWFLAKE;
            case WATER -> ParticleTypes.SPLASH;
            case HARD -> ParticleTypes.CRIT;
            case MUD_WET -> ParticleTypes.DRIPPING_WATER;
            case SOFT -> ParticleTypes.CLOUD;
            case BRAKE, AIR -> null;
        };
    }
}
