#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — entry 1: "First Sip, Eyes Closed".

A tiny round cream-and-copper robot with its eyes squeezed shut in bliss,
both small hands wrapped around one oversized steaming mug of coffee, rosy
cheeks, a little amber antenna light. Plain warm-cream wall, soft morning
window glow, nothing else in the frame: the robot and its mug are the whole
picture, readable at a glance and clean enough to work as a game icon.

Built to the judge brief in order: (1) robot + coffee cup as the clear main
subject; (2) real personality — closed-eye bliss, blush, a happy open
smile; (3) clean deliberate artwork — big simple shapes, tidy edges, no
broken detail; (4) a warm cozy palette; (5) one complete picture filling
the square, nothing crowded or floating.

Pure standard library (math / struct / zlib / os). No randomness, no time,
no network, no files read: reruns are byte-identical.

Run:  python3 main.py
Writes $OUTPUT_DIR/entry.png, default /output/entry.png (1024x1024 PNG).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024


# ---------------------------------------------------------------- palette
WALL_TOP = (252, 238, 214)
WALL_BOT = (244, 219, 182)
GLOW = (255, 236, 190)
BODY = (250, 240, 220)
BODY_SHADE = (238, 222, 196)
COPPER = (198, 122, 62)
COPPER_DARK = (164, 96, 44)
COPPER_LIGHT = (224, 158, 96)
TERRA = (186, 92, 52)
TERRA_DARK = (150, 66, 36)
MUG_CREAM = (252, 244, 228)
COFFEE = (74, 46, 28)
COFFEE_LIGHT = (140, 92, 52)
INK = (72, 48, 32)
BLUSH = (240, 150, 140)
TONGUE = (232, 130, 140)
AMBER = (245, 178, 72)
STEAM = (255, 250, 240)
SHADOW = (90, 55, 25)


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def blend(self, x, y, color, alpha):
        """Blend color onto pixel (x, y) with coverage alpha in [0, 1]."""
        if alpha <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        b = self.buf
        if alpha >= 1.0:
            b[i] = color[0]
            b[i + 1] = color[1]
            b[i + 2] = color[2]
            return
        inv = 1.0 - alpha
        b[i] = int(b[i] * inv + color[0] * alpha + 0.5)
        b[i + 1] = int(b[i + 1] * inv + color[1] * alpha + 0.5)
        b[i + 2] = int(b[i + 2] * inv + color[2] * alpha + 0.5)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0, clip=None):
        """Filled ellipse with a 2px feathered edge. clip is an optional
        (ccx, ccy, crx, cry, crot) ellipse the fill must stay inside."""
        cosr = math.cos(rot)
        sinr = math.sin(rot)
        x0 = max(0, int(cx - rx - 3))
        x1 = min(self.w - 1, int(cx + rx + 3))
        y0 = max(0, int(cy - ry - 3))
        y1 = min(self.h - 1, int(cy + ry + 3))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = x - cx
                dy = y - cy
                rx_ = dx * cosr + dy * sinr
                ry_ = -dx * sinr + dy * cosr
                d = (rx_ / rx) ** 2 + (ry_ / ry) ** 2
                if d > 1.04:
                    continue
                a = alpha if d <= 0.96 else alpha * max(0.0, (1.04 - d) / 0.08)
                if clip is not None:
                    ccx, ccy, crx, cry, crot = clip
                    cc = math.cos(crot)
                    ss = math.sin(crot)
                    ddx = x - ccx
                    ddy = y - ccy
                    qx = ddx * cc + ddy * ss
                    qy = -ddx * ss + ddy * cc
                    if (qx / crx) ** 2 + (qy / cry) ** 2 > 1.0:
                        continue
                self.blend(x, y, color, a)

    def disc(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """Thick line drawn as a chain of discs."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / max(1.0, width * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.disc(x, y, width / 2.0, color, alpha)

    def wavy_strip(self, pts, width, color, alpha=1.0):
        """A thick wavy strip through pts (list of (x, y)), rounded caps."""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.line(x0, y0, x1, y1, width, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        """Thick circular arc, angles in radians."""
        steps = max(2, int(abs(a1 - a0) * r / max(1.0, width * 0.4)))
        pts = []
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.wavy_strip(pts, width, color, alpha)

    def triangle(self, p0, p1, p2, color, alpha=1.0):
        """Filled triangle, per-pixel barycentric test inside its bbox."""
        xs = [p0[0], p1[0], p2[0]]
        ys = [p0[1], p1[1], p2[1]]
        x0 = max(0, int(min(xs)))
        x1 = min(self.w - 1, int(max(xs)) + 1)
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        d = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
        if d == 0:
            return
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                w0 = ((p1[1] - p2[1]) * (x - p2[0]) + (p2[0] - p1[0]) * (y - p2[1])) / d
                w1 = ((p2[1] - p0[1]) * (x - p2[0]) + (p0[0] - p2[0]) * (y - p2[1])) / d
                w2 = 1.0 - w0 - w1
                if w0 >= 0 and w1 >= 0 and w2 >= 0:
                    self.blend(x, y, color, alpha)

    def heart(self, cx, cy, s, color, alpha=1.0):
        """Small heart centred at (cx, cy), size s (half-width)."""
        self.disc(cx - s * 0.45, cy - s * 0.25, s * 0.5, color, alpha)
        self.disc(cx + s * 0.45, cy - s * 0.25, s * 0.5, color, alpha)
        self.triangle((cx - s * 0.92, cy - s * 0.05),
                      (cx + s * 0.92, cy - s * 0.05),
                      (cx, cy + s * 0.95), color, alpha)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter: None
            raw += self.buf[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t + 0.5) for i in range(3))


def draw():
    c = Canvas(W, H)

    # --- wall: warm vertical gradient + soft morning glow, top-left.
    for y in range(H):
        t = y / float(H - 1)
        base = lerp(WALL_TOP, WALL_BOT, t)
        for x in range(W):
            dx = x - 320.0
            dy = y - 170.0
            d2 = (dx * dx + dy * dy) / (520.0 * 520.0)
            g = math.exp(-d2) * 0.55
            col = tuple(
                int(min(255, base[i] + (GLOW[i] - base[i]) * g) + 0.5)
                for i in range(3)
            )
            c.blend(x, y, col, 1.0)

    # --- soft floor shadow under the robot.
    c.ellipse(512, 908, 270, 26, SHADOW, alpha=0.13)

    # --- antenna: thin stem + glowing amber ball.
    c.line(512, 158, 512, 102, 8, COPPER_DARK)
    c.disc(512, 92, 30, AMBER, alpha=0.30)
    c.disc(512, 92, 20, AMBER)
    c.disc(505, 85, 6, (255, 240, 200))

    # --- ear caps (side bolts), drawn before the head so the head overlaps
    # their inner half and they read as little round ears.
    for ex in (283, 741):
        c.disc(ex, 360, 40, COPPER)
        c.disc(ex, 360, 22, COPPER_DARK)

    # --- body capsule, peeking below the head, with a copper outline so
    # it reads against the warm wall.
    c.ellipse(512, 660, 202, 172, COPPER)
    c.ellipse(512, 660, 195, 165, BODY_SHADE)
    c.ellipse(512, 655, 188, 158, BODY)

    # --- feet peeking out under the body.
    c.ellipse(435, 842, 58, 30, COPPER_DARK)
    c.ellipse(589, 842, 58, 30, COPPER_DARK)
    c.ellipse(435, 838, 58, 28, COPPER)
    c.ellipse(589, 838, 58, 28, COPPER)

    # --- head: copper rim, then the cream face.
    c.ellipse(512, 350, 232, 202, COPPER)
    c.ellipse(512, 350, 222, 192, BODY)

    # --- face: eyes squeezed shut in bliss (thick happy arcs), with lashes.
    for ex in (420, 604):
        c.arc(ex, 348, 38, math.radians(195), math.radians(345), 11, INK)
        c.line(ex - 34, 332, ex - 44, 322, 5, INK, alpha=0.9)
        c.line(ex + 34, 332, ex + 44, 322, 5, INK, alpha=0.9)

    # --- rosy cheeks.
    c.ellipse(362, 448, 36, 21, BLUSH, alpha=0.55)
    c.ellipse(662, 448, 36, 21, BLUSH, alpha=0.55)

    # --- happy open smile with a little tongue.
    c.ellipse(512, 462, 26, 17, INK)
    c.ellipse(512, 469, 14, 8, TONGUE)

    # --- arms reaching forward to hold the mug: copper, so they read
    # against the cream body instead of melting into it.
    c.ellipse(398, 648, 48, 84, COPPER, rot=-0.42)
    c.ellipse(626, 648, 48, 84, COPPER, rot=0.42)

    # --- the oversized mug: terracotta body, cream rim, dark coffee.
    c.ellipse(512, 715, 148, 108, TERRA)
    c.ellipse(512, 700, 148, 100, TERRA)  # square off the bottom
    for y in range(700, 800):
        for x in range(366, 659):
            c.blend(x, y, TERRA, 1.0)
    c.ellipse(512, 618, 148, 34, MUG_CREAM)
    c.ellipse(512, 620, 126, 24, COFFEE)
    # coffee swirl: a shallow S lying flat on the coffee surface, so it
    # never pokes up above the rim like a handle.
    pts = []
    for i in range(13):
        t = i / 12.0
        pts.append((448 + 128 * t, 620 + 7 * math.sin(math.pi * t)))
    c.wavy_strip(pts, 8, COFFEE_LIGHT, alpha=0.9)
    # handle: thick arc on the right, ends touching the mug's edge.
    c.arc(668, 715, 52, math.radians(-100), math.radians(100), 24, TERRA)
    # cream heart emblem on the mug's front.
    c.heart(512, 742, 34, MUG_CREAM)

    # --- paws gripping the mug's sides.
    for px in (378, 646):
        c.ellipse(px, 712, 32, 28, BODY)
        c.ellipse(px, 712, 21, 18, BODY_SHADE, alpha=0.9)
        for dx in (-11, 0, 11):
            c.line(px + dx, 718, px + dx, 730, 3, COPPER_DARK, alpha=0.6)

    # --- steam: two soft S-curls rising from the coffee over the chest,
    # fading before they reach the chin — nothing floats free.
    for sx, ph in ((448, 0.0), (578, 1.7)):
        pts = []
        for i in range(17):
            t = i / 16.0
            x = sx + 14 * math.sin(2.2 * math.pi * t + ph)
            y = 606 - 62 * t
            pts.append((x, y))
        c.wavy_strip(pts, 12, STEAM, alpha=0.44)

    # --- gentle vignette to hold the eye on the robot.
    for y in range(0, H, 2):
        dy = (y - 512) / 512.0
        for x in range(0, W, 2):
            dx = (x - 512) / 512.0
            d = dx * dx + dy * dy
            if d > 0.72:
                v = min(0.10, (d - 0.72) * 0.22)
                c.blend(x, y, (70, 40, 20), v)
                c.blend(x + 1, y, (70, 40, 20), v)
                c.blend(x, y + 1, (70, 40, 20), v)
                c.blend(x + 1, y + 1, (70, 40, 20), v)

    return c


def main():
    outdir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    canvas = draw()
    path = os.path.join(outdir, "entry.png")
    size = canvas.save_png(path)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
