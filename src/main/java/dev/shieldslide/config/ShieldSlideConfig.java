package dev.shieldslide.config;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonParseException;
import dev.shieldslide.ShieldSlide;
import java.io.IOException;
import java.io.Reader;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public class ShieldSlideConfig {
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();

    public boolean enabled = true;
    public double maxSpeedBlocksPerTick = 1.45;
    public double durabilityWearMultiplier = 1.0;
    public int waxDurationSeconds = 60;
    public double waxFrictionMultiplier = 0.80;
    public double waxWearMultiplier = 0.50;
    public double slopeFallReduction = 0.50;
    public double flatFallReduction = 0.15;
    public boolean enableBrittleIceCrack = true;
    public int brittleIceBreakDelayTicks = 7;
    public boolean enableHydroplaning = true;
    public boolean enableSpinBoost = true;
    public int spinBoostCooldownTicks = 50;
    public boolean enableMobBowling = true;
    public int mobBowlingDurabilityCost = 3;
    public boolean enableCameraRoll = true;
    public boolean enableDynamicFov = true;
    public boolean showHud = true;
    public boolean useMinimalFirstPersonOverlay = false;
    public float soundVolume = 1.0f;
    public boolean spawnParticles = true;
    public List<String> shieldWhitelist = new ArrayList<>();
    public List<String> shieldBlacklist = new ArrayList<>();

    public void clamp() {
        maxSpeedBlocksPerTick = clampDouble(maxSpeedBlocksPerTick, 0.60, 1.65);
        durabilityWearMultiplier = clampDouble(durabilityWearMultiplier, 0.0, 5.0);
        waxDurationSeconds = clampInt(waxDurationSeconds, 10, 600);
        waxFrictionMultiplier = clampDouble(waxFrictionMultiplier, 0.40, 1.0);
        waxWearMultiplier = clampDouble(waxWearMultiplier, 0.0, 1.0);
        slopeFallReduction = clampDouble(slopeFallReduction, 0.0, 0.85);
        flatFallReduction = clampDouble(flatFallReduction, 0.0, 0.50);
        brittleIceBreakDelayTicks = clampInt(brittleIceBreakDelayTicks, 2, 40);
        spinBoostCooldownTicks = clampInt(spinBoostCooldownTicks, 10, 200);
        mobBowlingDurabilityCost = clampInt(mobBowlingDurabilityCost, 0, 20);
        soundVolume = (float) clampDouble(soundVolume, 0.0, 2.0);
        if (shieldWhitelist == null) {
            shieldWhitelist = new ArrayList<>();
        }
        if (shieldBlacklist == null) {
            shieldBlacklist = new ArrayList<>();
        }
    }

    private static double clampDouble(double value, double min, double max) {
        if (Double.isNaN(value) || Double.isInfinite(value)) {
            return min;
        }
        return Math.max(min, Math.min(max, value));
    }

    private static int clampInt(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }

    public static ShieldSlideConfig load(Path path) {
        if (Files.exists(path)) {
            try (Reader reader = Files.newBufferedReader(path, StandardCharsets.UTF_8)) {
                ShieldSlideConfig cfg = GSON.fromJson(reader, ShieldSlideConfig.class);
                if (cfg != null) {
                    cfg.clamp();
                    return cfg;
                }
            } catch (IOException | JsonParseException e) {
                ShieldSlide.LOGGER.warn("Failed to read config at {}, restoring defaults", path, e);
            }
        }
        ShieldSlideConfig defaults = new ShieldSlideConfig();
        defaults.clamp();
        save(path, defaults);
        return defaults;
    }

    public static void save(Path path, ShieldSlideConfig cfg) {
        try {
            if (path.getParent() != null) {
                Files.createDirectories(path.getParent());
            }
            try (Writer writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
                GSON.toJson(cfg, writer);
            }
        } catch (IOException e) {
            ShieldSlide.LOGGER.warn("Failed to save config at {}", path, e);
        }
    }
}
