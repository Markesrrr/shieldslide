package dev.shieldslide.config;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class ShieldSlideConfigTest {
    @Test
    void clampsInvalidValuesSafely() {
        ShieldSlideConfig cfg = new ShieldSlideConfig();
        cfg.maxSpeedBlocksPerTick = 99.0;
        cfg.durabilityWearMultiplier = -5.0;
        cfg.waxDurationSeconds = 1;
        cfg.waxFrictionMultiplier = 0.01;
        cfg.waxWearMultiplier = 3.0;
        cfg.slopeFallReduction = 2.0;
        cfg.flatFallReduction = -1.0;
        cfg.brittleIceBreakDelayTicks = 0;
        cfg.spinBoostCooldownTicks = 9999;
        cfg.soundVolume = Float.NaN;
        cfg.shieldWhitelist = null;
        cfg.shieldBlacklist = null;
        cfg.clamp();

        assertEquals(1.65, cfg.maxSpeedBlocksPerTick, 1e-6);
        assertEquals(0.0, cfg.durabilityWearMultiplier, 1e-6);
        assertEquals(10, cfg.waxDurationSeconds);
        assertEquals(0.40, cfg.waxFrictionMultiplier, 1e-6);
        assertEquals(1.0, cfg.waxWearMultiplier, 1e-6);
        assertEquals(0.85, cfg.slopeFallReduction, 1e-6);
        assertEquals(0.0, cfg.flatFallReduction, 1e-6);
        assertEquals(2, cfg.brittleIceBreakDelayTicks);
        assertEquals(200, cfg.spinBoostCooldownTicks);
        assertEquals(0.0f, cfg.soundVolume, 1e-6);
        assertTrue(cfg.shieldWhitelist.isEmpty());
        assertTrue(cfg.shieldBlacklist.isEmpty());
    }

    @Test
    void roundTripsJsonFile(@TempDir Path tempDir) {
        Path cfgFile = tempDir.resolve("shieldslide.json");
        ShieldSlideConfig loaded = ShieldSlideConfig.load(cfgFile);
        assertTrue(Files.exists(cfgFile));
        assertEquals(1.45, loaded.maxSpeedBlocksPerTick, 1e-6);

        loaded.maxSpeedBlocksPerTick = 1.25;
        loaded.waxDurationSeconds = 90;
        loaded.shieldWhitelist.add("example:custom_shield");
        ShieldSlideConfig.save(cfgFile, loaded);

        ShieldSlideConfig reloaded = ShieldSlideConfig.load(cfgFile);
        assertEquals(1.25, reloaded.maxSpeedBlocksPerTick, 1e-6);
        assertEquals(90, reloaded.waxDurationSeconds);
        assertEquals(1, reloaded.shieldWhitelist.size());
        assertEquals("example:custom_shield", reloaded.shieldWhitelist.get(0));
    }
}
