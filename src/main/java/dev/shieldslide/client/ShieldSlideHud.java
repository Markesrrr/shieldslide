package dev.shieldslide.client;

import dev.shieldslide.ShieldSlide;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.network.chat.Component;
//? if >=26.1 {
import net.minecraft.client.gui.GuiGraphicsExtractor;
//?} else {
/*import net.minecraft.client.gui.GuiGraphics;
*///?}

public final class ShieldSlideHud {
    private ShieldSlideHud() {
    }

    private static boolean isHudHidden(Minecraft mc) {
        //? if >=26.4 {
        return mc.gui.hud.isHidden();
        //?} else {
        /*return mc.options.hideGui;
        *///?}
    }

    //? if >=26.1 {
    public static void render(GuiGraphicsExtractor graphics) {
        if (!ShieldSlide.config().showHud) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || isHudHidden(mc)) {
            return;
        }
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(mc.player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        Font font = mc.font;
        int w = graphics.guiWidth();
        int h = graphics.guiHeight();
        int centerX = w / 2;
        int baseY = h - 62;
        int accent = 0xFF000000 | snap.surface.rgbColor();

        if (ShieldSlide.config().useMinimalFirstPersonOverlay) {
            String speedText = String.format("%.2f b/t", snap.smoothSpeed);
            int tw = font.width(speedText);
            int px = centerX - tw / 2;
            graphics.fill(px - 5, baseY - 2, px + tw + 5, baseY + font.lineHeight + 2, 0x99101620);
            graphics.fill(px - 5, baseY + font.lineHeight + 1, px + tw + 5, baseY + font.lineHeight + 2, accent);
            graphics.text(font, speedText, px, baseY, accent, true);
            return;
        }

        // Compact surf gauge bar
        int barW = 92;
        int barX0 = centerX - barW / 2;
        int barY0 = baseY + 11;
        float speedNorm = Math.max(0.0f, Math.min(1.0f, snap.smoothSpeed / 1.45f));
        int fillW = Math.round(barW * speedNorm);

        // Panel background with pixel border
        graphics.fill(barX0 - 4, baseY - 4, barX0 + barW + 4, barY0 + 8, 0xB80E141E);
        graphics.fill(barX0 - 4, baseY - 4, barX0 + barW + 4, baseY - 3, 0xFF3E516B);
        graphics.fill(barX0 - 4, barY0 + 7, barX0 + barW + 4, barY0 + 8, 0xFF1A2230);

        String surfaceLabel = Component.translatable(snap.surface.translationKey()).getString();
        graphics.text(font, surfaceLabel, barX0, baseY - 1, accent, true);

        // Wax timer or Spin ready indicator on right
        String rightTag;
        int rightColor;
        if (snap.waxed && snap.waxTicks > 0) {
            int sec = Math.max(1, (snap.waxTicks + 19) / 20);
            rightTag = "WAX " + sec + "s";
            rightColor = 0xFFFFD54F;
        } else if (snap.spinCooldownTicks <= 0) {
            rightTag = Component.translatable("hud.shieldslide.spin_ready").getString();
            rightColor = 0xFFC5F4FF;
        } else {
            rightTag = String.format("%.1fs", snap.spinCooldownTicks / 20.0f);
            rightColor = 0xFF8899AA;
        }
        int rw = font.width(rightTag);
        graphics.text(font, rightTag, barX0 + barW - rw, baseY - 1, rightColor, true);

        // Speed bar track + fill
        graphics.fill(barX0, barY0, barX0 + barW, barY0 + 4, 0xFF1D2633);
        if (fillW > 0) {
            graphics.fill(barX0, barY0, barX0 + fillW, barY0 + 4, accent);
        }

        // Subtle carve tilt tick on the track
        int tiltOffset = Math.round((snap.interpolatedCarveRoll() / 6.0f) * 20.0f);
        int tickX = centerX + tiltOffset;
        graphics.fill(tickX - 1, barY0 - 1, tickX + 1, barY0 + 5, 0xFFFFFFFF);
    }
    //?} else {
    /*public static void render(GuiGraphics graphics) {
        if (!ShieldSlide.config().showHud) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || isHudHidden(mc)) {
            return;
        }
        ClientSurfTracker.SurfSnapshot snap = ClientSurfTracker.get(mc.player.getId());
        if (snap == null || !snap.isActive()) {
            return;
        }
        Font font = mc.font;
        int w = graphics.guiWidth();
        int h = graphics.guiHeight();
        int centerX = w / 2;
        int baseY = h - 62;
        int accent = 0xFF000000 | snap.surface.rgbColor();

        if (ShieldSlide.config().useMinimalFirstPersonOverlay) {
            String speedText = String.format("%.2f b/t", snap.smoothSpeed);
            int tw = font.width(speedText);
            int px = centerX - tw / 2;
            graphics.fill(px - 5, baseY - 2, px + tw + 5, baseY + font.lineHeight + 2, 0x99101620);
            graphics.fill(px - 5, baseY + font.lineHeight + 1, px + tw + 5, baseY + font.lineHeight + 2, accent);
            graphics.drawString(font, speedText, px, baseY, accent, true);
            return;
        }

        int barW = 92;
        int barX0 = centerX - barW / 2;
        int barY0 = baseY + 11;
        float speedNorm = Math.max(0.0f, Math.min(1.0f, snap.smoothSpeed / 1.45f));
        int fillW = Math.round(barW * speedNorm);

        graphics.fill(barX0 - 4, baseY - 4, barX0 + barW + 4, barY0 + 8, 0xB80E141E);
        graphics.fill(barX0 - 4, baseY - 4, barX0 + barW + 4, baseY - 3, 0xFF3E516B);
        graphics.fill(barX0 - 4, barY0 + 7, barX0 + barW + 4, barY0 + 8, 0xFF1A2230);

        String surfaceLabel = Component.translatable(snap.surface.translationKey()).getString();
        graphics.drawString(font, surfaceLabel, barX0, baseY - 1, accent, true);

        String rightTag;
        int rightColor;
        if (snap.waxed && snap.waxTicks > 0) {
            int sec = Math.max(1, (snap.waxTicks + 19) / 20);
            rightTag = "WAX " + sec + "s";
            rightColor = 0xFFFFD54F;
        } else if (snap.spinCooldownTicks <= 0) {
            rightTag = Component.translatable("hud.shieldslide.spin_ready").getString();
            rightColor = 0xFFC5F4FF;
        } else {
            rightTag = String.format("%.1fs", snap.spinCooldownTicks / 20.0f);
            rightColor = 0xFF8899AA;
        }
        int rw = font.width(rightTag);
        graphics.drawString(font, rightTag, barX0 + barW - rw, baseY - 1, rightColor, true);

        graphics.fill(barX0, barY0, barX0 + barW, barY0 + 4, 0xFF1D2633);
        if (fillW > 0) {
            graphics.fill(barX0, barY0, barX0 + fillW, barY0 + 4, accent);
        }

        int tiltOffset = Math.round((snap.interpolatedCarveRoll() / 6.0f) * 20.0f);
        int tickX = centerX + tiltOffset;
        graphics.fill(tickX - 1, barY0 - 1, tickX + 1, barY0 + 5, 0xFFFFFFFF);
    }
    *///?}
}
